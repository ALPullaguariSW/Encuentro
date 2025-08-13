"""
API endpoints for template management
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db
from ..core.dependencies import get_current_user, get_current_active_user
from ..services.template_service import TemplateService
from ..schemas.template import (
    TemplateCreate,
    TemplateUpdate,
    TemplateResponse,
    TemplateListResponse,
    TemplateStats,
    TemplateSearchRequest,
    TemplateDuplicateRequest
)
from ..models.template import TemplateType, TemplateStatus

router = APIRouter()


@router.post("/", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_template(
    template_data: TemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Create a new notification template"""
    try:
        service = TemplateService(db)
        template = await service.create_template(template_data)
        return TemplateResponse.from_orm(template)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating template: {str(e)}"
        )


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get a specific template by ID"""
    try:
        service = TemplateService(db)
        template = await service.get_template(template_id)
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )
        
        return TemplateResponse.from_orm(template)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving template: {str(e)}"
        )


@router.get("/name/{template_name}", response_model=TemplateResponse)
async def get_template_by_name(
    template_name: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get a template by name"""
    try:
        service = TemplateService(db)
        template = await service.get_template_by_name(template_name)
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )
        
        return TemplateResponse.from_orm(template)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving template: {str(e)}"
        )


@router.get("/", response_model=TemplateListResponse)
async def list_templates(
    template_type: Optional[TemplateType] = Query(None, alias="type"),
    status_filter: Optional[TemplateStatus] = Query(None, alias="status"),
    category: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """List templates with optional filters"""
    try:
        service = TemplateService(db)
        templates = await service.list_templates(
            template_type=template_type,
            status=status_filter,
            category=category,
            limit=limit,
            offset=offset
        )
        
        return TemplateListResponse(
            templates=[TemplateResponse.from_orm(t) for t in templates],
            count=len(templates),
            limit=limit,
            offset=offset
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing templates: {str(e)}"
        )


@router.put("/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: int,
    template_data: TemplateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update a template"""
    try:
        service = TemplateService(db)
        
        # Check if template exists
        existing = await service.get_template(template_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )
        
        # Update template
        updated = await service.update_template(template_id, template_data)
        
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update template"
            )
        
        return TemplateResponse.from_orm(updated)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating template: {str(e)}"
        )


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Mark a template as inactive (soft delete)"""
    try:
        service = TemplateService(db)
        
        # Check if template exists
        existing = await service.get_template(template_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )
        
        # Mark as inactive
        success = await service.delete_template(template_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete template"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting template: {str(e)}"
        )


@router.post("/{template_id}/activate", response_model=TemplateResponse)
async def activate_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Activate a template"""
    try:
        service = TemplateService(db)
        
        # Check if template exists
        existing = await service.get_template(template_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )
        
        # Activate template
        success = await service.activate_template(template_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to activate template"
            )
        
        # Return updated template
        updated = await service.get_template(template_id)
        return TemplateResponse.from_orm(updated)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error activating template: {str(e)}"
        )


@router.post("/{template_id}/duplicate", response_model=TemplateResponse)
async def duplicate_template(
    template_id: int,
    duplicate_request: TemplateDuplicateRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Duplicate an existing template"""
    try:
        service = TemplateService(db)
        
        # Check if template exists
        existing = await service.get_template(template_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )
        
        # Duplicate template
        duplicate = await service.duplicate_template(template_id, duplicate_request.new_name)
        
        if not duplicate:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to duplicate template"
            )
        
        return TemplateResponse.from_orm(duplicate)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error duplicating template: {str(e)}"
        )


@router.post("/search", response_model=TemplateListResponse)
async def search_templates(
    search_request: TemplateSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Search templates by various criteria"""
    try:
        service = TemplateService(db)
        templates = await service.search_templates(search_request)
        
        return TemplateListResponse(
            templates=[TemplateResponse.from_orm(t) for t in templates],
            count=len(templates),
            limit=search_request.limit,
            offset=search_request.offset
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching templates: {str(e)}"
        )


@router.get("/stats/overview", response_model=TemplateStats)
async def get_template_stats(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get template statistics"""
    try:
        service = TemplateService(db)
        stats = await service.get_template_stats()
        return TemplateStats(**stats)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving template stats: {str(e)}"
        )


@router.get("/categories/available", response_model=List[str])
async def get_available_categories(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get list of available template categories"""
    try:
        service = TemplateService(db)
        categories = await service.get_categories()
        return categories
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving categories: {str(e)}"
        )


@router.get("/languages/available", response_model=List[str])
async def get_available_languages(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get list of available template languages"""
    try:
        service = TemplateService(db)
        languages = await service.get_languages()
        return languages
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving languages: {str(e)}"
        )
