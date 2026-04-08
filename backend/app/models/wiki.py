from pydantic import BaseModel


class WikiPageModel(BaseModel):
    number: str
    title: str
    slug: str
    description: str
    source_files: list[str]
    content: str
    citation_accuracy: float = 1.0


class WikiModel(BaseModel):
    repo_url: str
    owner: str
    repo_name: str
    title: str
    summary: str
    pages: list[WikiPageModel]
