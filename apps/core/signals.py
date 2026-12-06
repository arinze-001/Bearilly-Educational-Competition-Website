from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from apps.core.services.competition import qualify_for_grand_finale

from .models import Notification, Product, Prize, User, VideoSubmission


@receiver(pre_save, sender=VideoSubmission)
def remember_video_submission_state(instance, **kwargs):
    if kwargs.get("raw"):
        return
    if instance.pk:
        instance._previous_evaluation_state = type(instance).objects.filter(
            pk=instance.pk
        ).values(
            "ai_score",
            "review_status",
            "admin_score",
            "qualified_stage_3",
        ).first()
    else:
        instance._previous_evaluation_state = None


@receiver(post_save, sender=VideoSubmission)
def notify_video_submission_updates(instance, **kwargs):
    if kwargs.get("raw"):
        return
    previous = instance._previous_evaluation_state
    if instance.ai_score is not None and (
        previous is None or previous["ai_score"] is None
    ):
        Notification.objects.create(
            recipient=instance.student,
            notification_type=Notification.Type.AI_VIDEO_RESULT,
            title="AI video evaluation completed",
            message=(
                f"Your pitch received an AI score of {instance.ai_score}/100. "
                f"{instance.ai_feedback} Your submission is awaiting admin review."
            ),
        )
    elif previous and (
        previous["review_status"] != instance.review_status
        or previous["admin_score"] != instance.admin_score
    ):
        score = (
            f"{instance.admin_score}/100"
            if instance.admin_score is not None
            else "not provided"
        )
        Notification.objects.create(
            recipient=instance.student,
            notification_type=Notification.Type.ADMIN_VIDEO_RESULT,
            title="Admin video review updated",
            message=(
                f"Your video review is {instance.get_review_status_display().lower()}. "
                f"Admin score: {score}."
            ),
        )
    if instance.qualified_stage_3 and (
        previous is None or not previous["qualified_stage_3"]
    ):
        advanced = User.objects.filter(
            pk=instance.student_id,
            current_stage__lt=3,
        ).update(current_stage=3)
        if advanced:
            Notification.objects.create(
                recipient=instance.student,
                notification_type=Notification.Type.STAGE_PASSED,
                title="Stage 3 unlocked",
                message=(
                    "Your video pitch qualified you for Stage 3. "
                    "Young Creators Studio is now available."
                ),
            )
            unlocked_prizes = Prize.objects.filter(
                unlocked_at_stage=2
            ).count()
            if unlocked_prizes:
                Notification.objects.create(
                    recipient=instance.student,
                    notification_type=Notification.Type.PRIZE_UNLOCKED,
                    title="Stage 2 prizes unlocked",
                    message=(
                        f"You can now claim {unlocked_prizes} "
                        "Stage 2 prize(s)."
                    ),
                )
        qualify_for_grand_finale(instance.student_id)


@receiver(pre_save, sender=Product)
def remember_product_approval_state(instance, **kwargs):
    if kwargs.get("raw"):
        return
    if instance.pk:
        instance._previous_approval_status = type(instance).objects.filter(
            pk=instance.pk
        ).values_list("approval_status", flat=True).first()
    else:
        instance._previous_approval_status = None


@receiver(post_save, sender=Product)
def notify_product_approval(instance, created, **kwargs):
    if kwargs.get("raw"):
        return
    previous = instance._previous_approval_status
    if (
        instance.approval_status == Product.ApprovalStatus.APPROVED
        and (created or previous != Product.ApprovalStatus.APPROVED)
    ):
        Notification.objects.create(
            recipient=instance.student,
            notification_type=Notification.Type.PRODUCT_APPROVED,
            title="Your product was approved",
            message=f'"{instance.title}" has been approved.',
        )
        qualify_for_grand_finale(instance.student_id)
