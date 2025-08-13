"""
Template service for managing notification templates
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_, or_, func
from sqlalchemy.orm import selectinload

from ..models.template import Template, TemplateType, TemplateStatus
from ..schemas.template import TemplateCreate, TemplateUpdate, TemplateSearchRequest
from ..core.config import settings

logger = logging.getLogger(__name__)


class TemplateService:
    """Service for managing notification templates"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_template(self, template_data: TemplateCreate) -> Template:
        """Create a new notification template"""
        try:
            template = Template(**template_data.dict())
            self.db.add(template)
            await self.db.commit()
            await self.db.refresh(template)
            logger.info(f"Template created: {template.id}")
            return template
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creating template: {e}")
            raise
    
    async def get_template(self, template_id: int) -> Optional[Template]:
        """Get template by ID"""
        result = await self.db.execute(
            select(Template).where(Template.id == template_id)
        )
        return result.scalar_one_or_none()
    
    async def get_template_by_name(self, name: str) -> Optional[Template]:
        """Get template by name"""
        result = await self.db.execute(
            select(Template).where(
                and_(
                    Template.name == name,
                    Template.status == TemplateStatus.ACTIVE
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def list_templates(
        self,
        template_type: Optional[TemplateType] = None,
        status: Optional[TemplateStatus] = None,
        category: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Template]:
        """List templates with filters"""
        query = select(Template)
        
        if template_type:
            query = query.where(Template.type == template_type)
        
        if status:
            query = query.where(Template.status == status)
        
        if category:
            query = query.where(Template.category == category)
        
        query = query.order_by(Template.created_at.desc())
        query = query.offset(offset).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def update_template(
        self, 
        template_id: int, 
        template_data: TemplateUpdate
    ) -> Optional[Template]:
        """Update a template"""
        try:
            update_data = template_data.dict(exclude_unset=True)
            update_data["updated_at"] = datetime.utcnow()
            
            await self.db.execute(
                update(Template)
                .where(Template.id == template_id)
                .values(**update_data)
            )
            await self.db.commit()
            
            # Return updated template
            return await self.get_template(template_id)
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error updating template: {e}")
            raise
    
    async def delete_template(self, template_id: int) -> bool:
        """Mark template as inactive (soft delete)"""
        try:
            await self.db.execute(
                update(Template)
                .where(Template.id == template_id)
                .values(
                    status=TemplateStatus.INACTIVE,
                    updated_at=datetime.utcnow()
                )
            )
            await self.db.commit()
            logger.info(f"Template {template_id} marked as inactive")
            return True
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error deleting template: {e}")
            return False
    
    async def activate_template(self, template_id: int) -> bool:
        """Activate a template"""
        try:
            await self.db.execute(
                update(Template)
                .where(Template.id == template_id)
                .values(
                    status=TemplateStatus.ACTIVE,
                    updated_at=datetime.utcnow()
                )
            )
            await self.db.commit()
            logger.info(f"Template {template_id} activated")
            return True
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error activating template: {e}")
            return False
    
    async def increment_usage(self, template_id: int) -> bool:
        """Increment template usage count"""
        try:
            await self.db.execute(
                update(Template)
                .where(Template.id == template_id)
                .values(
                    usage_count=Template.usage_count + 1,
                    last_used_at=datetime.utcnow()
                )
            )
            await self.db.commit()
            return True
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error incrementing template usage: {e}")
            return False
    
    async def get_template_stats(self) -> Dict[str, Any]:
        """Get template statistics"""
        try:
            # Count by type
            type_counts = {}
            for template_type in TemplateType:
                result = await self.db.execute(
                    select(func.count(Template.id)).where(Template.type == template_type)
                )
                type_counts[template_type.value] = result.scalar()
            
            # Count by status
            status_counts = {}
            for status in TemplateStatus:
                result = await self.db.execute(
                    select(func.count(Template.id)).where(Template.status == status)
                )
                status_counts[status.value] = result.scalar()
            
            # Total count
            total_result = await self.db.execute(select(func.count(Template.id)))
            total_count = total_result.scalar()
            
            # Most used templates
            most_used_result = await self.db.execute(
                select(Template)
                .order_by(Template.usage_count.desc())
                .limit(5)
            )
            most_used = most_used_result.scalars().all()
            
            return {
                "total": total_count,
                "by_type": type_counts,
                "by_status": status_counts,
                "most_used": [
                    {
                        "id": t.id,
                        "name": t.name,
                        "usage_count": t.usage_count
                    }
                    for t in most_used
                ]
            }
            
        except Exception as e:
            logger.error(f"Error getting template stats: {e}")
            return {}
    
    async def search_templates(self, search_request: TemplateSearchRequest) -> List[Template]:
        """Search templates by various criteria"""
        try:
            query = select(Template).where(Template.status == TemplateStatus.ACTIVE)
            
            if search_request.query:
                search_term = f"%{search_request.query}%"
                query = query.where(
                    or_(
                        Template.name.ilike(search_term),
                        Template.description.ilike(search_term),
                        Template.content.ilike(search_term)
                    )
                )
            
            if search_request.template_type:
                query = query.where(Template.type == search_request.template_type)
            
            if search_request.category:
                query = query.where(Template.category == search_request.category)
            
            if search_request.tags:
                for tag in search_request.tags:
                    query = query.where(Template.tags.contains([tag]))
            
            query = query.order_by(Template.usage_count.desc())
            query = query.offset(search_request.offset).limit(search_request.limit)
            
            result = await self.db.execute(query)
            return result.scalars().all()
            
        except Exception as e:
            logger.error(f"Error searching templates: {e}")
            return []
    
    async def duplicate_template(self, template_id: int, new_name: str) -> Optional[Template]:
        """Duplicate an existing template"""
        try:
            original = await self.get_template(template_id)
            if not original:
                return None
            
            # Create new template with copied data
            duplicate_data = {
                "name": new_name,
                "type": original.type,
                "subject": original.subject,
                "title": original.title,
                "content": original.content,
                "variables": original.variables,
                "default_values": original.default_values,
                "description": f"Copy of {original.name}",
                "category": original.category,
                "tags": original.tags,
                "status": TemplateStatus.DRAFT
            }
            
            duplicate = Template(**duplicate_data)
            self.db.add(duplicate)
            await self.db.commit()
            await self.db.refresh(duplicate)
            
            logger.info(f"Template {template_id} duplicated as {duplicate.id}")
            return duplicate
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error duplicating template: {e}")
            raise
    
    async def get_categories(self) -> List[str]:
        """Get list of available template categories"""
        try:
            result = await self.db.execute(
                select(Template.category)
                .where(Template.status == TemplateStatus.ACTIVE)
                .distinct()
            )
            categories = result.scalars().all()
            return [cat for cat in categories if cat]
        except Exception as e:
            logger.error(f"Error getting categories: {e}")
            return []
    
    async def get_languages(self) -> List[str]:
        """Get list of available template languages"""
        try:
            result = await self.db.execute(
                select(Template.language)
                .where(Template.status == TemplateStatus.ACTIVE)
                .distinct()
            )
            languages = result.scalars().all()
            return [lang for lang in languages if lang]
        except Exception as e:
            logger.error(f"Error getting languages: {e}")
            return []
