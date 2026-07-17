from pydantic import BaseModel


class StudentOptimizationRequest(BaseModel):

    preference: str