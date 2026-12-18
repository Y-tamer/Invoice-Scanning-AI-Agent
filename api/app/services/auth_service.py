
from sqlalchemy.orm import Session

from app.database.models import User
from app.schemas.schemas import UserRegister
from app.security import hash_password


def register_user(db: Session, user_data: UserRegister):

    # Check whether the email already exists
    existing_user = (
        db.query(User)
        .filter(User.email == user_data.email)
        .first()
    )

    if existing_user:
        return None

    # Hash the password
    hashed_password = hash_password(user_data.password)

    # Create the new user
    new_user = User(
        name=user_data.name,
        email=user_data.email,
        hashed_password=hashed_password,
        role="user"
    )

    # Save to PostgreSQL
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


from app.security import verify_password


def authenticate_user(
    db: Session,
    email: str,
    password: str
):
    # Find the user by email
    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    # Check whether the user exists
    if not user:
        return None

    # Check whether the account is active
    if not user.is_active:
        return None

    # Verify the submitted password
    if not verify_password(password, user.hashed_password):
        return None

    return user





