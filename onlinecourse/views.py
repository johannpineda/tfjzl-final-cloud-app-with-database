from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Course, Question, Submission


def course_details(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    return render(
        request,
        "onlinecourse/course_details_bootstrap.html",
        {"course": course},
    )


@login_required
def submit(request, course_id):
    """
    Grade the submitted exam answers and save a Submission.
    Checkbox fields are expected to use the name:
        choice_<question_id>
    """
    course = get_object_or_404(Course, pk=course_id)

    if request.method != "POST":
        return redirect("onlinecourse:course_details", course_id=course.id)

    total_score = 0
    earned_score = 0

    questions = Question.objects.filter(
        lesson__course=course
    ).prefetch_related("choices")

    for question in questions:
        total_score += question.grade

        selected_ids = [
            int(value)
            for value in request.POST.getlist(f"choice_{question.id}")
            if value.isdigit()
        ]

        if question.is_get_score(selected_ids):
            earned_score += question.grade

    submission = Submission.objects.create(
        user=request.user,
        course=course,
        score=earned_score,
    )

    return redirect(
        "onlinecourse:show_exam_result",
        course_id=course.id,
        submission_id=submission.id,
    )


@login_required
def show_exam_result(request, course_id, submission_id):
    """
    Display the exam result, including score and pass/fail status.
    """
    course = get_object_or_404(Course, pk=course_id)
    submission = get_object_or_404(
        Submission,
        pk=submission_id,
        user=request.user,
        course=course,
    )

    questions = Question.objects.filter(
        lesson__course=course
    ).prefetch_related("choices")

    total_score = sum(question.grade for question in questions)
    percentage = (
        round((submission.score / total_score) * 100)
        if total_score > 0
        else 0
    )

    context = {
        "course": course,
        "submission": submission,
        "questions": questions,
        "total_score": total_score,
        "percentage": percentage,
        "passed": percentage >= 70,
    }

    return render(
        request,
        "onlinecourse/exam_result.html",
        context,
    )
