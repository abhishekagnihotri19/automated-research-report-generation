from pydantic import BaseModel, Field

class RequestReport(BaseModel):
    topic: str = Field(..., description="Enter topic of Research")
    max_analysts:int= Field(1, description= "Description of Analyst")

class FeedbackRequest(BaseModel):
    thread_id:str
    feedback:str

class LoginRequest(BaseModel):
    username:str = Field(..., min_length=3, max_length=15, description="Username for login")
    password:str= Field(..., min_length=8, max_length=72, description= "LogIn Password")

class SignupRequest(BaseModel):
    username:str= Field(...,min_length=3, max_length=15, description="Username for SignUp")
    password:str= Field(...,min_length=8, max_length=72, description= "Signup Password")