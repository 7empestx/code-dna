"""
Sample Python module for testing Code DNA analysis.

This module demonstrates various Python patterns and styles
that Code DNA can analyze and fingerprint.
"""

from typing import Optional, List
from dataclasses import dataclass
import json


@dataclass
class User:
    """Represents a user in the system."""

    user_id: int
    username: str
    email: str
    is_active: bool = True

    def to_dict(self) -> dict:
        """Convert user to dictionary representation."""
        return {
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "is_active": self.is_active,
        }


class UserRepository:
    """Repository for managing user data."""

    def __init__(self):
        self._users: dict[int, User] = {}
        self._next_id = 1

    def create_user(self, username: str, email: str) -> User:
        """Create a new user."""
        user = User(
            user_id=self._next_id,
            username=username,
            email=email,
        )
        self._users[user.user_id] = user
        self._next_id += 1
        return user

    def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        return self._users.get(user_id)

    def get_all_users(self) -> List[User]:
        """Get all users."""
        return list(self._users.values())

    def update_user(self, user_id: int, **kwargs) -> Optional[User]:
        """Update user attributes."""
        user = self._users.get(user_id)
        if user is None:
            return None

        for key, value in kwargs.items():
            if hasattr(user, key):
                setattr(user, key, value)

        return user

    def delete_user(self, user_id: int) -> bool:
        """Delete a user."""
        if user_id in self._users:
            del self._users[user_id]
            return True
        return False

    def find_by_username(self, username: str) -> Optional[User]:
        """Find user by username."""
        for user in self._users.values():
            if user.username == username:
                return user
        return None

    def get_active_users(self) -> List[User]:
        """Get all active users using list comprehension."""
        return [user for user in self._users.values() if user.is_active]


def calculate_statistics(numbers: List[float]) -> dict:
    """
    Calculate basic statistics for a list of numbers.

    Args:
        numbers: List of numeric values

    Returns:
        Dictionary containing mean, min, max, and sum
    """
    if not numbers:
        return {"mean": 0, "min": 0, "max": 0, "sum": 0}

    total = sum(numbers)
    count = len(numbers)

    return {
        "mean": total / count,
        "min": min(numbers),
        "max": max(numbers),
        "sum": total,
        "count": count,
    }


def process_data(data: List[dict], filter_key: str, filter_value: any) -> List[dict]:
    """
    Process and filter a list of dictionaries.

    Uses nested conditionals to demonstrate complexity.
    """
    results = []

    for item in data:
        if filter_key in item:
            if item[filter_key] == filter_value:
                processed = {}
                for key, value in item.items():
                    if isinstance(value, str):
                        processed[key] = value.strip().lower()
                    elif isinstance(value, (int, float)):
                        processed[key] = value
                    else:
                        processed[key] = str(value)
                results.append(processed)

    return results


def validate_email(email: str) -> bool:
    """Simple email validation."""
    if not email or "@" not in email:
        return False

    parts = email.split("@")
    if len(parts) != 2:
        return False

    local, domain = parts
    if not local or not domain:
        return False

    if "." not in domain:
        return False

    return True


# Example usage
if __name__ == "__main__":
    repo = UserRepository()

    # Create some users
    alice = repo.create_user("alice", "alice@example.com")
    bob = repo.create_user("bob", "bob@example.com")
    charlie = repo.create_user("charlie", "charlie@example.com")

    # Deactivate one user
    repo.update_user(bob.user_id, is_active=False)

    # Get active users
    active = repo.get_active_users()
    print(f"Active users: {[u.username for u in active]}")

    # Calculate some statistics
    numbers = [1.5, 2.3, 4.7, 3.2, 5.1]
    stats = calculate_statistics(numbers)
    print(f"Statistics: {json.dumps(stats, indent=2)}")
