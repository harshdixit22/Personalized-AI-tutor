#models/student.py
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List

@dataclass
class Student:
    student_id: str
    name: str
    email: str
    created_at: Optional[datetime] = None
    last_active: Optional[datetime] = None
