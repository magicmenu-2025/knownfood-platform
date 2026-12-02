"""Public canonical sitemap reads. Shards are zero-based and ordered by creation and UUID."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy import func, literal_column, select, tuple_

from packages.core.models import CanonicalProduct as Product
from services.api.dependencies import DB

router = APIRouter(prefix="/v1/sitemap", tags=["Sitemap"])
ShardSize = Annotated[int, Query(ge=1, le=50000)]
CACHE = "public, max-age=3600, s-maxage=3600"


class Manifest(BaseModel):
    total_products: int
    shard_size: int
    total_shards: int
    last_modified: datetime | None


class SitemapItem(BaseModel):
    slug: str
    updated_at: datetime


class SitemapShard(BaseModel):
    shard_index: int
    count: int
    items: list[SitemapItem]


@router.get("/manifest")
def manifest(db: DB, response: Response, shard_size: ShardSize = 25000) -> Manifest:
    active = Product.status == literal_column("'active'")
    latest = select(Product.updated_at).where(active).order_by(Product.updated_at.desc()).limit(1)
    total, modified = db.execute(
        select(func.count(), latest.scalar_subquery()).select_from(Product).where(active)
    ).one()
    response.headers["Cache-Control"] = CACHE
    return Manifest(
        total_products=total,
        shard_size=shard_size,
        total_shards=(total + shard_size - 1) // shard_size,
        last_modified=modified,
    )


@router.get("/shards/{shard_index}")
def shard(
    db: DB, response: Response, shard_index: int, shard_size: ShardSize = 25000
) -> SitemapShard:
    if shard_index < 0 or shard_index * shard_size >= 2**63:
        raise HTTPException(404, "Sitemap shard out of range", headers={"Cache-Control": CACHE})
    order = (Product.created_at, Product.id)
    active = Product.status == literal_column("'active'")
    query = select(Product.slug, Product.updated_at).where(active)
    if shard_index:
        # Locate the boundary in the covering index. Read the page by key in the same snapshot.
        boundary = (
            select(*order)
            .where(active)
            .order_by(*order)
            .offset(shard_index * shard_size - 1)
            .limit(1)
        )
        query = query.where(tuple_(*order) > boundary.scalar_subquery())
    items = [
        SitemapItem(slug=slug, updated_at=stamp)
        for slug, stamp in db.execute(query.order_by(*order).limit(shard_size))
    ]
    if not items:
        raise HTTPException(404, "Sitemap shard out of range", headers={"Cache-Control": CACHE})
    response.headers["Cache-Control"] = CACHE
    return SitemapShard(shard_index=shard_index, count=len(items), items=items)
