# SQLAlchemy Async Pitfalls (FastAPI + SQLAlchemy 2.0)

## MissingGreenlet Error
```
pydantic_core._pydantic_core.ValidationError: 1 validation error for SiteResponse
updated_at
  Error extracting attribute: MissingGreenlet: greenlet_spawn has not been called; can't call await_only() here.
```

### Cause
- Relationship or column with `onupdate=func.now()` accessed after session closed
- Pydantic `model_validate()` tries to load `updated_at` but session is expired
- Common in `return SiteResponse.model_validate(site)` after `await db.flush()`

### Solutions
1. **Expire on commit false**:
```python
async def get_db():
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
```

2. **Explicit refresh before validate**:
```python
await db.refresh(site)
return SiteResponse.model_validate(site)
```

3. **Select only needed columns**:
```python
result = await db.execute(
    select(Site.id, Site.name, Site.timezone, Site.updated_at, ...)
    .where(Site.id == site_id)
)
site = result.one()
return SiteResponse.model_validate(site, from_attributes=True)
```

## Relationship Loading
- Default: lazy loading → fails outside session
- Use `selectinload()` for collections:
```python
result = await db.execute(
    select(Site).options(selectinload(Site.cameras)).where(Site.id == site_id)
)
```

## Datetime Columns
```python
created_at: Mapped[datetime] = mapped_column(
    DateTime, server_default=func.now()
)
updated_at: Mapped[datetime] = mapped_column(
    DateTime, server_default=func.now(), onupdate=func.now()
)
```
- `server_default` runs on INSERT (DB side)
- `onupdate` runs on UPDATE (DB side) — but only if SQLAlchemy detects change
- For async, prefer explicit `site.updated_at = datetime.utcnow()` in code

## Pydantic from_attributes
```python
class SiteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # enables ORM mode
    
    id: str
    updated_at: datetime  # Must be loaded before session expires
```

## Session Management in FastAPI
```python
# Dependency
async def get_db():
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session

# In endpoint
@router.patch("/{site_id}")
async def update_site(site_id: str, req: SiteUpdate, db: AsyncSession = Depends(get_db)):
    site = await db.get(Site, site_id)
    for k, v in req.model_dump(exclude_unset=True).items():
        setattr(site, k, v)
    await db.flush()
    await db.refresh(site)  # Critical for updated_at
    return SiteResponse.model_validate(site)
```

## Common Patterns
| Pattern | Correct Async Version |
|---------|----------------------|
| `session.query(Model).get(id)` | `await session.get(Model, id)` |
| `session.query(Model).filter(...).all()` | `result = await session.execute(select(Model).where(...)); result.scalars().all()` |
| `session.add(obj)` | `session.add(obj); await session.flush()` |
| `session.commit()` | `await session.commit()` |
| `session.delete(obj)` | `await session.delete(obj); await session.flush()` |