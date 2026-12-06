from pydantic import BaseModel


class Credentials(BaseModel):
    user_id: str
    password: str
