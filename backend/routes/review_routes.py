"""Rating and review API routes."""

from flask import Blueprint, g, request

from backend.decorators import csrf_protect, error_response, role_required, success_response
from backend.services.auth_service import ServiceError
from backend.services.review_service import list_public_reviews, list_user_reviews, submit_review

review_bp = Blueprint("reviews", __name__, url_prefix="/api/reviews")


@review_bp.get("/public")
def api_public_reviews():
    reviews = list_public_reviews()
    return success_response({"reviews": reviews})


@review_bp.get("/my")
@role_required("user")
def api_my_reviews():
    data = list_user_reviews(g.current_user["id"])
    return success_response(data)


@review_bp.post("")
@role_required("user")
@csrf_protect
def api_submit_review():
    data = request.get_json(silent=True) or {}
    try:
        review = submit_review(g.current_user["id"], data)
        return success_response({"review": review}, message="Thank you! Your review has been published.", status_code=201)
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)
