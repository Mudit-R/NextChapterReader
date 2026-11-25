from fastapi import APIRouter, HTTPException

from study_library import (
    BookSlug,
    PageNumber,
    StudyBookNotFound,
    StudyCatalog,
    StudyPage,
    StudyPageOutOfScope,
    StudySearchRequest,
    StudySearchResult,
    get_study_library,
)


router = APIRouter(prefix="/api/study", tags=["Public study library"])


@router.get("/books", response_model=StudyCatalog)
def list_books() -> StudyCatalog:
    return get_study_library().catalog()


@router.post("/search", response_model=StudySearchResult)
def search_passages(request: StudySearchRequest) -> StudySearchResult:
    try:
        return get_study_library().search(request)
    except StudyBookNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/books/{book_id}/pages/{page}", response_model=StudyPage)
def read_page(book_id: BookSlug, page: PageNumber, through_page: PageNumber) -> StudyPage:
    try:
        return get_study_library().read_page(book_id, page, through_page)
    except StudyBookNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except StudyPageOutOfScope as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
