from django.db import transaction

from apps.core.models import Notification, Product, User, VideoSubmission


@transaction.atomic
def qualify_for_grand_finale(student_id):
    has_qualified_video = VideoSubmission.objects.filter(
        student_id=student_id,
        qualified_stage_3=True,
    ).exists()
    has_approved_product = Product.objects.filter(
        student_id=student_id,
        approval_status=Product.ApprovalStatus.APPROVED,
    ).exists()
    if not has_qualified_video or not has_approved_product:
        return False

    updated = User.objects.filter(
        pk=student_id,
        qualified_for_finale=False,
    ).update(qualified_for_finale=True, current_stage=4)
    if updated:
        Notification.objects.create(
            recipient_id=student_id,
            notification_type=Notification.Type.FINALE_QUALIFIED,
            title="You qualified for the grand finale!",
            message=(
                "Your Stage 2 video qualified you for Stage 3 and your "
                "Stage 3 product was approved. You are now qualified for "
                "the grand finale."
            ),
        )
        return True

    User.objects.filter(
        pk=student_id,
        qualified_for_finale=True,
        current_stage__lt=4,
    ).update(current_stage=4)
    return False
