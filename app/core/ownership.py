from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.plan import Plan
from app.models.resource import ResourceCategory
from app.models.user import User


def require_owned_plan(plan_id: int, user: User, db: Session) -> Plan:
    """Return the plan when it belongs to the user, otherwise raise 404."""
    plan = db.query(Plan).filter(Plan.id == plan_id, Plan.user_id == user.id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    return plan


def require_owned_category(category_id: int, user: User, db: Session) -> ResourceCategory:
    """Return the resource category when it belongs to the user, otherwise raise 404."""
    category = (
        db.query(ResourceCategory)
        .filter(ResourceCategory.id == category_id, ResourceCategory.user_id == user.id)
        .first()
    )
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return category
