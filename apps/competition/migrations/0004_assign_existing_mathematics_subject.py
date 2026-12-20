from django.db import migrations


def assign_existing_mathematics_subject(apps, schema_editor):
    CompetitionSubject = apps.get_model("competition", "Subject")
    Examination = apps.get_model("examinations", "Examination")
    Question = apps.get_model("examinations", "Question")

    database = schema_editor.connection.alias

    examinations = (
        Examination.objects.using(database)
        .filter(title__icontains="Mathematics")
        .select_related("competition_category")
    )

    for examination in examinations:
        category = examination.competition_category
        competition_id = category.competition_id

        subject, created = CompetitionSubject.objects.using(
            database
        ).get_or_create(
            competition_id=competition_id,
            name="Mathematics",
            defaults={
                "slug": "mathematics",
                "description": (
                    "Mathematics subject for the BEARILLY "
                    "National Academic Challenge."
                ),
                "is_active": True,
            },
        )

        # Make Mathematics available to the examination's division.
        subject.available_categories.add(category)

        # Assign the existing examination to Mathematics.
        examination.subject_id = subject.pk
        examination.save(
            using=database,
            update_fields=["subject"],
        )

        # Preserve and classify existing questions in this category.
        Question.objects.using(database).filter(
            category_id=category.pk,
            subject__isnull=True,
        ).update(subject_id=subject.pk)


class Migration(migrations.Migration):

    dependencies = [
        ("competition", "0003_subject"),
        (
            "examinations",
            "0002_examination_subject_question_subject",
        ),
    ]

    operations = [
        migrations.RunPython(
            assign_existing_mathematics_subject,
            migrations.RunPython.noop,
        ),
    ]