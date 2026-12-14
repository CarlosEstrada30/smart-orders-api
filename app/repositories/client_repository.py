from typing import Optional, List
from sqlalchemy import or_
from sqlalchemy.orm import Session, Query
from .base import BaseRepository
from ..models.client import Client
from ..schemas.client import ClientCreate, ClientUpdate


class ClientRepository(BaseRepository[Client, ClientCreate, ClientUpdate]):
    def __init__(self):
        super().__init__(Client)

    def get_by_email(self, db: Session, *, email: str) -> Optional[Client]:
        return db.query(Client).filter(Client.email == email).first()

    def _filtered_query(
            self,
            db: Session,
            *,
            search: Optional[str] = None,
            active_only: bool = False) -> Query:
        """Construye la consulta base de clientes con filtros opcionales."""
        query = db.query(Client)
        if active_only:
            query = query.filter(Client.is_active.is_(True))
        term = search.strip() if search else ""
        if term:
            pattern = f"%{term}%"
            query = query.filter(or_(
                Client.name.ilike(pattern),
                Client.phone.ilike(pattern),
                Client.nit.ilike(pattern),
                Client.email.ilike(pattern),
                Client.address.ilike(pattern),
            ))
        return query

    def get_filtered(
            self,
            db: Session,
            *,
            search: Optional[str] = None,
            active_only: bool = False,
            skip: int = 0,
            limit: Optional[int] = 100) -> List[Client]:
        """Obtiene clientes filtrados con un orden estable (nombre, id).

        El orden estable evita que la paginación repita u omita registros.
        Con limit=None se devuelven todos los registros desde skip.
        """
        query = (
            self._filtered_query(db, search=search, active_only=active_only)
            .order_by(Client.name.asc(), Client.id.asc())
            .offset(skip)
        )
        if limit is not None:
            query = query.limit(limit)
        return query.all()

    def count_filtered(
            self,
            db: Session,
            *,
            search: Optional[str] = None,
            active_only: bool = False) -> int:
        """Cuenta los clientes que cumplen los mismos filtros."""
        return self._filtered_query(
            db, search=search, active_only=active_only).count()

    def get_active_clients(
            self,
            db: Session,
            *,
            skip: int = 0,
            limit: int = 100) -> List[Client]:
        return self.get_filtered(
            db, active_only=True, skip=skip, limit=limit)

    def search_by_name(self, db: Session, *, name: str) -> List[Client]:
        return db.query(Client).filter(Client.name.ilike(f"%{name}%")).all()

    def get_by_nit(self, db: Session, *, nit: str) -> Optional[Client]:
        return db.query(Client).filter(Client.nit == nit).first()
