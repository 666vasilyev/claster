"""
Главный файл для запуска сервиса кластеризации комментариев.
Использует реальные комментарии из базы данных через SQLAlchemy.
"""

import logging
from src.services.clusterization import CommentClusterizationService
from src.db.comment import CommentRepositorySQLAlchemy

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Настройки базы данных
DATABASE_PARAMS = {
    'host': 'localhost',
    'port': 5432,
    'database': 'strag',
    'user': 'postgres',
    'password': '123'
}
COMMENTS_LIMIT = 100  # Количество комментариев для обработки


def get_comments_from_db(connection_params: dict, limit: int = None) -> list[str]:
    """
    Получает комментарии из базы данных.
    
    Args:
        connection_params: Параметры подключения к базе данных
        limit: Максимальное количество комментариев для загрузки
        
    Returns:
        Список текстов комментариев
    """
    try:
        comment_repo = CommentRepositorySQLAlchemy(connection_params)
        comments = comment_repo.get_all_comment_texts(limit)
        logger.info(f"Загружено {len(comments)} комментариев из базы данных")
        return comments
    except Exception as e:
        logger.error(f"Ошибка при получении комментариев: {e}")
        return []


def get_database_statistics(connection_params: dict) -> dict:
    """
    Получает статистику базы данных.
    
    Args:
        connection_params: Параметры подключения к базе данных
        
    Returns:
        Словарь со статистикой
    """
    try:
        comment_repo = CommentRepositorySQLAlchemy(connection_params)
        stats = comment_repo.get_comments_statistics()
        return stats
    except Exception as e:
        logger.error(f"Ошибка при получении статистики: {e}")
        return {}


def main():
    """Основная функция для запуска сервиса кластеризации."""
    
    try:
        print("СЕРВИС КЛАСТЕРИЗАЦИИ КОММЕНТАРИЕВ")
        print("="*60)
        print(f"База данных: {DATABASE_PARAMS['host']}:{DATABASE_PARAMS['port']}/{DATABASE_PARAMS['database']}")
        print(f"Пользователь: {DATABASE_PARAMS['user']}")
        print(f"Лимит комментариев: {COMMENTS_LIMIT}")
        print("="*60)
        
        # Получаем статистику базы данных
        print("Получаем статистику базы данных...")
        db_stats = get_database_statistics(DATABASE_PARAMS)
        if db_stats:
            print(f"Всего комментариев в базе: {db_stats.get('total_comments', 0)}")
            print(f"Уникальных пользователей: {db_stats.get('unique_users', 0)}")
            print(f"Уникальных постов: {db_stats.get('unique_posts', 0)}")
            print(f"Диапазон дат: {db_stats.get('oldest_comment')} - {db_stats.get('newest_comment')}")
        
        print("\n" + "="*60)
        
        # Получаем комментарии из базы данных
        comments = get_comments_from_db(DATABASE_PARAMS, COMMENTS_LIMIT)
        
        if not comments:
            print("Не найдено комментариев в базе данных")
            return
        
        print(f"Обрабатываем {len(comments)} комментариев из базы данных...")
        
        # Создаем сервис кластеризации
        clusterization_service = CommentClusterizationService()
        
        # Кластеризуем комментарии
        results = clusterization_service.cluster_comments(comments)
        
        # Вывод результатов
        clusterization_service.print_results(results, show_details=True)
        
        # Сохранение результатов в JSON
        print("\n" + "="*80)
        print("СОХРАНЕНИЕ РЕЗУЛЬТАТОВ")
        print("="*80)
        saved_file = clusterization_service.save_results_to_json(results)
        print(f"Результаты сохранены в файл: {saved_file}")
        
        # Сводная информация
        stats = clusterization_service.get_cluster_statistics(results)
        print("\n" + "="*80)
        print("СВОДНАЯ ИНФОРМАЦИЯ")
        print("="*80)
        print(f"Всего комментариев: {stats['total_comments']}")
        print(f"Классифицировано: {stats['classified_comments']}")
        print(f"Не классифицировано: {stats['unclassified_comments']}")
        print(f"Средняя уверенность: {stats['average_confidence']:.4f}")
        
        print("\nРаспределение по кластерам:")
        for cluster, count in stats['cluster_distribution'].items():
            if cluster is None:
                cluster_name = "Не классифицировано"
            elif cluster == "migrants_extremists":
                cluster_name = "Мигранты/Экстремисты"
            elif cluster == "online_earnings":
                cluster_name = "Заработок в интернете"
            else:
                cluster_name = cluster
            
            percentage = (count / stats['total_comments']) * 100
            print(f"  {cluster_name}: {count} ({percentage:.1f}%)")
    
    except Exception as e:
        logger.error(f"Ошибка при работе с базой данных: {e}")
        print(f"Ошибка: {e}")


if __name__ == "__main__":
    main()
