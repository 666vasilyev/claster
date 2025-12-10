import logging
from typing import List
from contextlib import contextmanager
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker, Session

from src.db.models import CommentORM, Base

logger = logging.getLogger(__name__)

class CommentRepositorySQLAlchemy:
    def __init__(self, connection_params: dict) -> None:
        """
        Инициализация репозитория с параметрами подключения к PostgreSQL.
        
        Args:
            connection_params: Словарь с параметрами подключения
                {'host': str, 'port': int, 'database': str, 'user': str, 'password': str}
        """
        self.connection_params = connection_params
        
        # Создаем движок SQLAlchemy
        connection_string = (
            f"postgresql://{connection_params['user']}:{connection_params['password']}"
            f"@{connection_params['host']}:{connection_params['port']}/{connection_params['database']}"
        )
        
        self.engine = create_engine(connection_string, echo=False)
        
        # Создаем фабрику сессий
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

    @contextmanager
    def get_session(self):
        """Контекстный менеджер для работы с сессией SQLAlchemy."""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Ошибка в сессии базы данных: {e}")
            raise
        finally:
            session.close()

    def create_tables(self):
        """Создает таблицы в базе данных."""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Таблицы созданы успешно")
        except Exception as e:
            logger.error(f"Ошибка при создании таблиц: {e}")
            raise

    def get_all_comment_texts(self, limit: int = None) -> List[str]:
        """
        Получает все тексты комментариев из базы данных.
        
        Args:
            limit: Максимальное количество комментариев для загрузки
            
        Returns:
            List[str]: Список текстов комментариев
        """
        logger.info("Начинаем загрузку всех текстов комментариев...")
        
        try:
            with self.get_session() as session:
                # Создаем запрос
                stmt = select(CommentORM.text)
                
                if limit:
                    stmt = stmt.limit(limit)
                    logger.info(f"Ограничиваем выборку {limit} комментариями")
                
                # Выполняем запрос
                result = session.execute(stmt)
                texts = [row[0] for row in result.fetchall()]
                
                logger.info(f"Загружено {len(texts)} текстов комментариев")
                return texts
                
        except Exception as e:
            logger.error(f"Ошибка при загрузке комментариев: {e}")
            return []

    def get_comments_by_date_range(self, start_date: str, end_date: str, limit: int = None) -> List[str]:
        """
        Получает комментарии за определенный период времени.
        
        Args:
            start_date: Начальная дата в формате 'YYYY-MM-DD'
            end_date: Конечная дата в формате 'YYYY-MM-DD'
            limit: Максимальное количество комментариев для загрузки
            
        Returns:
            List[str]: Список текстов комментариев
        """
        logger.info(f"Загружаем комментарии с {start_date} по {end_date}...")
        
        try:
            with self.get_session() as session:
                # Создаем запрос с фильтрацией по дате
                stmt = (
                    select(CommentORM.text)
                    .where(
                        CommentORM.created_at >= start_date,
                        CommentORM.created_at <= end_date
                    )
                    .order_by(CommentORM.created_at.desc())
                )
                
                if limit:
                    stmt = stmt.limit(limit)
                
                # Выполняем запрос
                result = session.execute(stmt)
                texts = [row[0] for row in result.fetchall()]
                
                logger.info(f"Загружено {len(texts)} комментариев за указанный период")
                return texts
                
        except Exception as e:
            logger.error(f"Ошибка при загрузке комментариев по датам: {e}")
            return []

    def get_comments_by_post_id(self, post_id: int, limit: int = None) -> List[str]:
        """
        Получает комментарии к определенному посту.
        
        Args:
            post_id: ID поста
            limit: Максимальное количество комментариев для загрузки
            
        Returns:
            List[str]: Список текстов комментариев
        """
        logger.info(f"Загружаем комментарии к посту {post_id}...")
        
        try:
            with self.get_session() as session:
                # Создаем запрос с фильтрацией по post_id
                stmt = (
                    select(CommentORM.text)
                    .where(CommentORM.post_id == post_id)
                    .order_by(CommentORM.created_at.desc())
                )
                
                if limit:
                    stmt = stmt.limit(limit)
                
                # Выполняем запрос
                result = session.execute(stmt)
                texts = [row[0] for row in result.fetchall()]
                
                logger.info(f"Загружено {len(texts)} комментариев к посту {post_id}")
                return texts
                
        except Exception as e:
            logger.error(f"Ошибка при загрузке комментариев к посту: {e}")
            return []

    def get_comments_by_owner_id(self, owner_id: int, limit: int = None) -> List[str]:
        """
        Получает комментарии определенного пользователя.
        
        Args:
            owner_id: ID владельца комментария
            limit: Максимальное количество комментариев для загрузки
            
        Returns:
            List[str]: Список текстов комментариев
        """
        logger.info(f"Загружаем комментарии пользователя {owner_id}...")
        
        try:
            with self.get_session() as session:
                # Создаем запрос с фильтрацией по owner_id
                stmt = (
                    select(CommentORM.text)
                    .where(CommentORM.owner_id == owner_id)
                    .order_by(CommentORM.created_at.desc())
                )
                
                if limit:
                    stmt = stmt.limit(limit)
                
                # Выполняем запрос
                result = session.execute(stmt)
                texts = [row[0] for row in result.fetchall()]
                
                logger.info(f"Загружено {len(texts)} комментариев пользователя {owner_id}")
                return texts
                
        except Exception as e:
            logger.error(f"Ошибка при загрузке комментариев пользователя: {e}")
            return []

    def get_total_comments_count(self) -> int:
        """
        Получает общее количество комментариев в базе данных.
        
        Returns:
            int: Общее количество комментариев
        """
        try:
            with self.get_session() as session:
                # Создаем запрос для подсчета
                stmt = select(func.count(CommentORM.id))
                
                # Выполняем запрос
                result = session.execute(stmt)
                count = result.scalar()
                
                logger.info(f"Общее количество комментариев в базе: {count}")
                return count
                
        except Exception as e:
            logger.error(f"Ошибка при получении количества комментариев: {e}")
            return 0

    def get_comments_statistics(self) -> dict:
        """
        Получает статистику по комментариям.
        
        Returns:
            dict: Словарь со статистикой
        """
        try:
            with self.get_session() as session:
                # Общее количество комментариев
                total_count_stmt = select(func.count(CommentORM.id))
                total_count = session.execute(total_count_stmt).scalar()
                
                # Количество уникальных пользователей
                unique_users_stmt = select(func.count(func.distinct(CommentORM.owner_id)))
                unique_users = session.execute(unique_users_stmt).scalar()
                
                # Количество уникальных постов
                unique_posts_stmt = select(func.count(func.distinct(CommentORM.post_id)))
                unique_posts = session.execute(unique_posts_stmt).scalar()
                
                # Самый старый комментарий
                oldest_stmt = select(func.min(CommentORM.created_at))
                oldest_comment = session.execute(oldest_stmt).scalar()
                
                # Самый новый комментарий
                newest_stmt = select(func.max(CommentORM.created_at))
                newest_comment = session.execute(newest_stmt).scalar()
                
                stats = {
                    'total_comments': total_count,
                    'unique_users': unique_users,
                    'unique_posts': unique_posts,
                    'oldest_comment': oldest_comment,
                    'newest_comment': newest_comment
                }
                
                logger.info(f"Статистика комментариев: {stats}")
                return stats
                
        except Exception as e:
            logger.error(f"Ошибка при получении статистики комментариев: {e}")
            return {}
