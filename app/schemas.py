"""Modelos Pydantic (entrada e saída da API)."""
from pydantic import BaseModel, Field


class UserIn(BaseModel):
    name: str = Field(min_length=1, examples=["Milena"])
    favorite_genres: list[str] = Field(default_factory=list, examples=[["Sci-Fi", "Drama"]])


class UserOut(UserIn):
    user_id: int


class ItemIn(BaseModel):
    title: str = Field(min_length=1, examples=["Duna"])
    genres: list[str] = Field(default_factory=list, examples=[["Sci-Fi", "Adventure"]])


class ItemOut(ItemIn):
    item_id: int


class RatingIn(BaseModel):
    item_id: int
    rating: float = Field(ge=0.5, le=5)  # no MovieLens as notas vão de 0.5 a 5


class PreferencesIn(BaseModel):
    favorite_genres: list[str]


class Recommendation(BaseModel):
    item_id: int
    title: str
    genres: list[str]
    score: float
    reason: str  # explicação de por que o filme foi recomendado


class SimilarItem(BaseModel):
    item_id: int
    title: str
    genres: list[str]
    score: float
