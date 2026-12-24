from typing import Literal, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from starlette.concurrency import run_in_threadpool

from app.database import get_db
from app.repositories.movies import MovieRepository
from app.schemas import MovieCreate, MovieOut, MovieUpdate
from app.dependencies import require_admin, require_any_role
from app.services.enrichment import enrich_movie

router = APIRouter(prefix="/movies", tags=["movies"])


def get_movie_repo(conn=Depends(get_db)):
    return MovieRepository(conn)


def not_found(movie_id: int):
    return HTTPException(status_code=404, detail=f"Movie {movie_id} not found")


@router.post("", response_model=MovieOut, status_code=201)
async def create_movie(payload: MovieCreate, 
                       background_tasks: BackgroundTasks, 
                       repo=Depends(get_movie_repo), 
                       _admin=Depends(require_admin),
                       ):
    movie = await run_in_threadpool(
        repo.create, payload.title, payload.director, payload.release_year
    )
    background_tasks.add_task(enrich_movie, movie["id"], movie["title"], movie["release_year"])
    return movie


@router.get("", response_model=list[MovieOut])
def list_movies(
    title: Optional[str] = Query(default=None, min_length=1, max_length=255),
    sort_by: Literal["id", "title", "release_year", "rating"] = "id",
    order: Literal["asc", "desc"] = "asc",
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    repo=Depends(get_movie_repo),
    _user=Depends(require_any_role),
):
    return repo.list_movies(title, sort_by, order, limit, offset)


@router.get("/{movie_id}", response_model=MovieOut)
def get_movie(movie_id: int, repo=Depends(get_movie_repo), _user=Depends(require_any_role),):
    movie = repo.get(movie_id)
    if movie is None:
        raise not_found(movie_id)
    return movie


@router.patch("/{movie_id}", response_model=MovieOut)
def update_movie(movie_id: int, payload: MovieUpdate, repo=Depends(get_movie_repo), _admin=Depends(require_admin),):
    if repo.get(movie_id) is None:
        raise not_found(movie_id)
    return repo.update(movie_id, payload.model_dump(exclude_unset=True))


@router.delete("/{movie_id}", status_code=204)
def delete_movie(movie_id: int, repo=Depends(get_movie_repo), _admin=Depends(require_admin),):
    if not repo.delete(movie_id):
        raise not_found(movie_id)
    return Response(status_code=204)
