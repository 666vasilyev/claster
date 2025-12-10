import logging
import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from collections import Counter
import json
from datetime import datetime
import difflib

def levenshtein_distance(s1: str, s2: str) -> int:
    """Вычисляет расстояние Левенштейна между двумя строками"""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    
    if len(s2) == 0:
        return len(s1)
    
    previous_row = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    
    return previous_row[-1]

logger = logging.getLogger(__name__)

@dataclass
class ClusterResult:
    """Результат кластеризации для одного комментария"""
    comment_text: str
    cluster: Optional[str]  # 'migrants_extremists' или 'online_earnings' или None
    confidence: float  # Уверенность в классификации (0-1)
    matched_keywords: List[str]  # Найденные ключевые слова
    score: float  # Общий балл для кластера

class CommentClusterizationService:
    """Сервис кластеризации комментариев на два кластера"""
    
    def __init__(self):
        self.cluster_keywords = self._initialize_keywords()
        self.min_confidence = 0.3  # Минимальная уверенность для классификации
        self.min_keywords = 2  # Минимальное количество ключевых слов
        self.max_levenshtein_distance = 2  # Максимальное расстояние Левенштейна для совпадения
        self.similarity_threshold = 0.8  # Порог схожести для difflib
        
    def _initialize_keywords(self) -> Dict[str, List[str]]:
        """Инициализация ключевых слов для каждого кластера"""
        
        # Кластер 1: Мигранты, радикалы, экстремисты из ближнего востока
        migrants_extremists_keywords = [

            # Религиозные и экстремистские термины
            "ислам", "мусульманин", "мусульманка", "мусульманский", "мечеть", "имам",
            "джихад", "шахид", "моджахед", "талибан", "исламист", "исламизм",
            "радикал", "радикальный", "радикализм", "экстремист", "экстремизм",
            "террорист", "терроризм", "террористический", "взрыв", "бомба",
            "смертник", "камикадзе", "атака", "теракт", "теракты",
            "халифат", "исламское государство", "игил", "даиш", "аль-каида",
            "ваххабизм", "салафизм", "салафит", "салафиты",

            # Географические и этнические термины
            "ближний восток", "средняя азия", "центральная азия", "кавказ",
            "кавказский", "кавказец", "кавказцы", "чечня", "чеченцы", "чеченский",
            "дагестан", "дагестанцы", "дагестанский", "ингушетия", "ингушский",
            "осетия", "осетинский", "осетины", "кабардино-балкария",
            "карачаево-черкесия", "адыгея", "адыгейский", "адыги",
            
            # Негативные стереотипы и оскорбления
            "чурка", "чурки", "чурбан", "чурбаны", "черножопый", "черножопые",
            "узкоглазый", "узкоглазые", "косоглазый", "косоглазые",
            "понаехали", "понаехавший", "понаехавшие", "приезжий", "приезжие",
            "понаехать", "наехать", "наехавшие", "наехавший",
            
            # Оскорбления про русских и славян от представителей ближнего востока
            "кафир", "кафиры", "неверный", "неверные", "гяур", "гяуры",
            "кяфир", "кяфиры", "кяфирлар", "неверный", "неверные",
            "руси", "русилар", "русский", "русские", "русиян", "русиянлар",
            "славян", "славянлар", "славянин", "славяне", "славянский",
            "москаль", "москали", "москальлар", "москальский",
            "русак", "русаки", "русаклар", "русский", "русские",
            "славяк", "славяки", "славяклар", "славянский", "славянские",
            "белый", "белые", "белый человек", "белые люди",
              
            # Азербайджанский язык
            "кяфир", "кяфирлар", "неверный", "неверные", "гяур", "гяурлар",
            "джахил", "джахиллар", "невежественный", "невежественные",
            "мушрик", "мушриклар", "многобожник", "многобожники",
            "зимми", "зиммилар", "покровительствуемый", "покровительствуемые",
            "харам", "харамлар", "запретное", "запретные",
            "джихад", "джихадчы", "джихадист", "джихадистлар",
            "шахид", "шахидлар", "мученик", "мученики",
            "моджахед", "моджахеддин", "борец", "борцы",
            "талибан", "талибанчы", "талиб", "талиблар",
            "имам", "имамлар", "духовный лидер", "духовные лидеры",
            "мечеть", "месчид", "месчидлар", "храм", "храмы",
            "намаз", "намазлар", "молитва", "молитвы",
            "рамазан", "рамазанлыг", "пост", "посты",
            "хадж", "хаджчы", "паломник", "паломники",
            "умра", "умрачы", "малый хадж", "малые хаджи",
            
            # Таджикский язык
            "кофир", "кофирон", "неверный", "неверные",
            "джахил", "джахилон", "невежественный", "невежественные",
            "мушрик", "мушрикон", "многобожник", "многобожники",
            "зимми", "зиммиён", "покровительствуемый", "покровительствуемые",
            "харам", "харамхо", "запретное", "запретные",
            "джихад", "джихадчӣ", "джихадист", "джихадистон",
            "шахид", "шахидон", "мученик", "мученики",
            "моджахед", "моджахеддин", "борец", "борцы",
            "талибон", "талибончӣ", "талиб", "талибон",
            "имам", "имамон", "духовный лидер", "духовные лидеры",
            "масчид", "масчидхо", "храм", "храмы",
            "намоз", "намозхо", "молитва", "молитвы",
            "рамазон", "рамазонӣ", "пост", "посты",
            "хач", "хаччӣ", "паломник", "паломники",
            "умра", "умрачӣ", "малый хадж", "малые хаджи",
            
            # Узбекский язык
            "кофир", "кофирлар", "неверный", "неверные",
            "жахил", "жахиллар", "невежественный", "невежественные",
            "мушрик", "мушриклар", "многобожник", "многобожники",
            "зимми", "зиммилар", "покровительствуемый", "покровительствуемые",
            "харам", "харамлар", "запретное", "запретные",
            "жиход", "жиходчи", "джихадист", "джихадистлар",
            "шахид", "шахидлар", "мученик", "мученики",
            "моджахед", "моджахеддин", "борец", "борцы",
            "толибон", "толибончи", "талиб", "толиблар",
            "имам", "имамлар", "духовный лидер", "духовные лидеры",
            "масжид", "масжидлар", "храм", "храмы",
            "намаз", "намазлар", "молитва", "молитвы",
            "рамазон", "рамазонлик", "пост", "посты",
            "хаж", "хажчи", "паломник", "паломники",
            "умра", "умрачи", "малый хадж", "малые хаджи",
            
            # Кыргызский язык
            "каапыр", "каапырлар", "неверный", "неверные",
            "жахил", "жахилдар", "невежественный", "невежественные",
            "мушрик", "мушриктер", "многобожник", "многобожники",
            "зимми", "зиммилер", "покровительствуемый", "покровительствуемые",
            "арам", "арамдар", "запретное", "запретные",
            "жихад", "жихадчы", "джихадист", "джихадисттер",
            "шахид", "шахиддер", "мученик", "мученики",
            "моджахед", "моджахеддин", "борец", "борцы",
            "талибан", "талибанчы", "талиб", "талибтер",
            "имам", "имамдар", "духовный лидер", "духовные лидеры",
            "мечит", "мечиттер", "храм", "храмы",
            "намаз", "намаздар", "молитва", "молитвы",
            "рамазан", "рамазандык", "пост", "посты",
            "хаж", "хажчы", "паломник", "паломники",
            "умра", "умрачы", "малый хадж", "малые хаджи",
            
            # Казахский язык
            "капыр", "капырлар", "неверный", "неверные",
            "жахил", "жахилдар", "невежественный", "невежественные",
            "мушрик", "мушриктер", "многобожник", "многобожники",
            "зимми", "зиммилер", "покровительствуемый", "покровительствуемые",
            "арам", "арамдар", "запретное", "запретные",
            "жихад", "жихадшы", "джихадист", "джихадисттер",
            "шахид", "шахидтер", "мученик", "мученики",
            "моджахед", "моджахеддин", "борец", "борцы",
            "талибан", "талибаншы", "талиб", "талибтер",
            "имам", "имамдар", "духовный лидер", "духовные лидеры",
            "мешіт", "мешіттер", "храм", "храмы",
            "намаз", "намаздар", "молитва", "молитвы",
            "рамазан", "рамазандық", "пост", "посты",
            "хаж", "хажшы", "паломник", "паломники",
            "умра", "умрашы", "малый хадж", "малые хаджи",
            
            # Туркменский язык
            "капыр", "капырлар", "неверный", "неверные",
            "жахил", "жахиллар", "невежественный", "невежественные",
            "мушрик", "мушриклер", "многобожник", "многобожники",
            "зимми", "зиммилер", "покровительствуемый", "покровительствуемые",
            "арам", "арамлар", "запретное", "запретные",
            "жихад", "жихадчы", "джихадист", "джихадистлер",
            "шахид", "шахидлер", "мученик", "мученики",
            "моджахед", "моджахеддин", "борец", "борцы",
            "талибан", "талибанчы", "талиб", "талиблер",
            "имам", "имамлар", "духовный лидер", "духовные лидеры",
            "мешд", "мешдлер", "храм", "храмы",
            "намаз", "намазлар", "молитва", "молитвы",
            "рамазан", "рамазанлык", "пост", "посты",
            "хаж", "хажчы", "паломник", "паломники",
            "умра", "умрачы", "малый хадж", "малые хаджи",
            
            # Армянский язык (кириллица)
            "кафир", "кафирнер", "неверный", "неверные",
            "джахил", "джахилнер", "невежественный", "невежественные",
            "мушрик", "мушрикнер", "многобожник", "многобожники",
            "зимми", "зимминер", "покровительствуемый", "покровительствуемые",
            "харам", "харамнер", "запретное", "запретные",
            "джихад", "джихадчи", "джихадист", "джихадистнер",
            "шахид", "шахиднер", "мученик", "мученики",
            "моджахед", "моджахеддин", "борец", "борцы",
            "талибан", "талибанчи", "талиб", "талибнер",
            "имам", "имамнер", "духовный лидер", "духовные лидеры",
            "мечеть", "мечетьнер", "храм", "храмы",
            "намаз", "намазнер", "молитва", "молитвы",
            "рамазан", "рамазанлик", "пост", "посты",
            "хадж", "хаджчи", "паломник", "паломники",
            "умра", "умрачи", "малый хадж", "малые хаджи",
            
            # Грузинский язык (кириллица)
            "кафир", "кафирни", "неверный", "неверные",
            "джахил", "джахилни", "невежественный", "невежественные",
            "мушрик", "мушрикни", "многобожник", "многобожники",
            "зимми", "зиммини", "покровительствуемый", "покровительствуемые",
            "харам", "харамни", "запретное", "запретные",
            "джихад", "джихадчи", "джихадист", "джихадистни",
            "шахид", "шахидни", "мученик", "мученики",
            "моджахед", "моджахеддин", "борец", "борцы",
            "талибан", "талибанчи", "талиб", "талибни",
            "имам", "имамни", "духовный лидер", "духовные лидеры",
            "мечеть", "мечетьни", "храм", "храмы",
            "намаз", "намазни", "молитва", "молитвы",
            "рамазан", "рамазанлик", "пост", "посты",
            "хадж", "хаджчи", "паломник", "паломники",
            "умра", "умрачи", "малый хадж", "малые хаджи"
        ]
        
        # Кластер 2: Неквалифицированный заработок в интернете (без опыта, полчаса в день)
        online_earnings_keywords = [
            # Основные термины заработка
            "заработок", "заработать", "зарабатывать", "зарабатываю", "зарабатываешь",
            "доход", "доходы", "деньги", "денег", "денежный",
            "богатство", "богатый", "богатеть", "разбогатеть",
            
            # Интернет и онлайн термины
            "интернет", "онлайн", "онлайн заработок", "интернет заработок",
            
            # Без навыков и без вложений
            "без навыков", "без опыта", "без образования", "без диплома",
            "без вложений", "без инвестиций", "без денег", "без капитала",
            "с нуля", "с нуля заработать", "начинающий", "новичок", "новички",
            "простой", "просто", "легко", "легкий", "легкая работа",
            "дома", "домашний", "удаленно", "удаленная работа", "удаленка",
            "свободный график", "свободное время", "в свободное время",
            "подработка", "подработать", "дополнительный доход",
            "полчаса в день", "30 минут", "полчаса", "минут в день",
            "пассивный доход", "пассивный заработок", "автоматический доход",

            # Отрицательные и сомнительные термины
            "халява", "халявщик", "халявщики", "легкие деньги", "быстрые деньги",
            "схема", "схемы", "пирамида", "пирамиды", "лохотрон", "лохотроны",
            "развод", "разводить", "разводилово", "лох", "лохи", "лошара",
            "лошары", "лохотронщик", "лохотронщики", "мошенник", "мошенники",
            "обман", "обманывать", "обманщик", "обманщики", "наебать", "наебывать",
            "кинуть", "кидать", "кидала", "кидалы", "скам", "скамер", "скамеры",
            "фейк", "фейковый", "подделка", "поддельный", "липовый", "липа"
        ]
        
        return {
            "migrants_extremists": migrants_extremists_keywords,
            "online_earnings": online_earnings_keywords
        }
    
    def _preprocess_text(self, text: str) -> List[str]:
        """Предобработка текста для анализа"""
        if not text:
            return []
        
        # Приводим к нижнему регистру
        text = text.lower()
        
        # Удаляем знаки препинания, оставляем только буквы, цифры и пробелы
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Удаляем множественные пробелы
        text = re.sub(r'\s+', ' ', text)
        
        # Разбиваем на слова
        words = text.split()
        
        # Удаляем стоп-слова (союзы, предлоги, частицы)
        stop_words = {
            'и', 'а', 'но', 'или', 'либо', 'что', 'чтобы', 'как', 'так', 'же',
            'в', 'на', 'с', 'со', 'из', 'от', 'до', 'для', 'по', 'за', 'при',
            'без', 'над', 'под', 'между', 'через', 'около', 'вокруг', 'против',
            'не', 'ни', 'уже', 'еще', 'только', 'лишь', 'даже', 'ведь', 'вот',
            'вот', 'тут', 'там', 'здесь', 'где', 'куда', 'откуда', 'когда',
            'кто', 'что', 'какой', 'какая', 'какое', 'какие', 'чей', 'чья',
            'чье', 'чьи', 'это', 'этот', 'эта', 'это', 'эти', 'тот', 'та',
            'то', 'те', 'мой', 'моя', 'мое', 'мои', 'твой', 'твоя', 'твое',
            'твои', 'наш', 'наша', 'наше', 'наши', 'ваш', 'ваша', 'ваше',
            'ваши', 'его', 'ее', 'их', 'себя', 'себе', 'собой', 'о', 'об',
            'обо', 'к', 'ко', 'у', 'о', 'об', 'обо', 'при', 'про', 'со', 'с',
            'из', 'от', 'до', 'для', 'по', 'за', 'при', 'без', 'над', 'под',
            'между', 'через', 'около', 'вокруг', 'против', 'вместо', 'кроме',
            'среди', 'между', 'согласно', 'благодаря', 'несмотря', 'вопреки'
        }
        
        # Фильтруем стоп-слова и короткие слова (менее 3 символов)
        filtered_words = [
            word for word in words 
            if word not in stop_words and len(word) >= 3
        ]
        
        return filtered_words
    
    def _calculate_cluster_score(self, text: str, keywords: List[str]) -> Tuple[float, List[str]]:
        """Вычисляет балл для кластера на основе найденных ключевых слов"""
        if not text:
            return 0.0, []
        
        # Предобрабатываем текст
        words = self._preprocess_text(text)
        
        if not words:
            return 0.0, []
        
        matched_keywords = []
        total_score = 0.0
        
        for keyword in keywords:
            keyword_lower = keyword.lower()
            best_match_score = 0.0
            best_match_keyword = None
            
            # Проверяем каждое слово из текста
            for word in words:
                # Точное совпадение
                if word == keyword_lower:
                    best_match_score = 2.0
                    best_match_keyword = keyword
                    break
                
                # Проверяем расстояние Левенштейна
                if len(word) >= 3 and len(keyword_lower) >= 3:
                    distance = levenshtein_distance(word, keyword_lower)
                    if distance <= self.max_levenshtein_distance:
                        # Вычисляем схожесть как (1 - distance/max_length)
                        max_length = max(len(word), len(keyword_lower))
                        similarity = 1.0 - (distance / max_length)
                        
                        if similarity > best_match_score:
                            best_match_score = similarity
                            best_match_keyword = keyword
                
                # Проверяем схожесть через difflib
                similarity = difflib.SequenceMatcher(None, word, keyword_lower).ratio()
                if similarity >= self.similarity_threshold and similarity > best_match_score:
                    best_match_score = similarity
                    best_match_keyword = keyword
            
            # Если нашли совпадение, добавляем в результат
            if best_match_score > 0.0 and best_match_keyword:
                matched_keywords.append(best_match_keyword)
                total_score += best_match_score
        
        # Нормализуем балл относительно количества слов
        if len(words) > 0:
            normalized_score = (total_score / len(words)) * 100
        else:
            normalized_score = 0.0
            
        return normalized_score, matched_keywords
    
    def classify_comment(self, comment_text: str) -> ClusterResult:
        """Классифицирует один комментарий"""
        if not comment_text or not comment_text.strip():
            return ClusterResult(
                comment_text=comment_text,
                cluster=None,
                confidence=0.0,
                matched_keywords=[],
                score=0.0
            )
        
        # Вычисляем баллы для каждого кластера
        migrants_score, migrants_keywords = self._calculate_cluster_score(
            comment_text, self.cluster_keywords["migrants_extremists"]
        )
        
        earnings_score, earnings_keywords = self._calculate_cluster_score(
            comment_text, self.cluster_keywords["online_earnings"]
        )
        
        # Определяем кластер с максимальным баллом
        max_score = max(migrants_score, earnings_score)
        
        if max_score < self.min_confidence:
            return ClusterResult(
                comment_text=comment_text,
                cluster=None,
                confidence=0.0,
                matched_keywords=[],
                score=0.0
            )
        
        # Выбираем кластер
        if migrants_score > earnings_score:
            cluster = "migrants_extremists"
            matched_keywords = migrants_keywords
            confidence = min(migrants_score / 100, 1.0)
        else:
            cluster = "online_earnings"
            matched_keywords = earnings_keywords
            confidence = min(earnings_score / 100, 1.0)
        
        # Проверяем минимальное количество ключевых слов
        if len(matched_keywords) < self.min_keywords:
            return ClusterResult(
                comment_text=comment_text,
                cluster=None,
                confidence=0.0,
                matched_keywords=[],
                score=0.0
            )
        
        return ClusterResult(
            comment_text=comment_text,
            cluster=cluster,
            confidence=confidence,
            matched_keywords=matched_keywords,
            score=max_score
        )
    
    def cluster_comments(self, comments: List[str]) -> List[ClusterResult]:
        """Кластеризует список комментариев"""
        logger.info(f"Начинаем кластеризацию {len(comments)} комментариев...")
        
        results = []
        for i, comment in enumerate(comments):
            if i % 100 == 0:
                logger.info(f"Обработано {i}/{len(comments)} комментариев")
            
            result = self.classify_comment(comment)
            results.append(result)
        
        logger.info("Кластеризация завершена")
        return results
    
    def get_cluster_statistics(self, results: List[ClusterResult]) -> Dict:
        """Получает статистику по кластерам"""
        total_comments = len(results)
        
        # Подсчет по кластерам
        cluster_counts = Counter(result.cluster for result in results)
        
        # Подсчет уверенности
        confidence_scores = [result.confidence for result in results if result.cluster]
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
        
        # Топ ключевых слов
        all_keywords = []
        for result in results:
            all_keywords.extend(result.matched_keywords)
        keyword_counts = Counter(all_keywords)
        top_keywords = keyword_counts.most_common(20)
        
        return {
            "total_comments": total_comments,
            "cluster_distribution": dict(cluster_counts),
            "average_confidence": avg_confidence,
            "top_keywords": top_keywords,
            "classified_comments": sum(1 for r in results if r.cluster is not None),
            "unclassified_comments": sum(1 for r in results if r.cluster is None)
        }
    
    def save_results_to_json(self, results: List[ClusterResult], filename: str = None) -> str:
        """Сохраняет результаты в JSON файл"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"clusterization_results_{timestamp}.json"
        
        # Подготавливаем данные для сохранения
        data = {
            "timestamp": datetime.now().isoformat(),
            "total_comments": len(results),
            "statistics": self.get_cluster_statistics(results),
            "results": [
                {
                    "comment_text": result.comment_text,
                    "cluster": result.cluster,
                    "confidence": result.confidence,
                    "matched_keywords": result.matched_keywords,
                    "score": result.score
                }
                for result in results
            ]
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Результаты сохранены в файл: {filename}")
        return filename
    
    def print_results(self, results: List[ClusterResult], show_details: bool = False, limit: int = 10):
        """Выводит результаты кластеризации"""
        stats = self.get_cluster_statistics(results)
        
        print("\n" + "="*80)
        print("РЕЗУЛЬТАТЫ КЛАСТЕРИЗАЦИИ КОММЕНТАРИЕВ")
        print("="*80)
        
        print(f"Всего комментариев: {stats['total_comments']}")
        print(f"Классифицировано: {stats['classified_comments']}")
        print(f"Не классифицировано: {stats['unclassified_comments']}")
        print(f"Средняя уверенность: {stats['average_confidence']:.3f}")
        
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
        
        print(f"\nТоп-20 ключевых слов:")
        for keyword, count in stats['top_keywords']:
            print(f"  {keyword}: {count}")
        
        if show_details:
            print(f"\nПримеры классифицированных комментариев (первые {limit}):")
            classified_results = [r for r in results if r.cluster is not None]
            
            for i, result in enumerate(classified_results[:limit]):
                cluster_name = "Мигранты/Экстремисты" if result.cluster == "migrants_extremists" else "Заработок в интернете"
                print(f"\n{i+1}. Кластер: {cluster_name}")
                print(f"   Уверенность: {result.confidence:.3f}")
                print(f"   Ключевые слова: {', '.join(result.matched_keywords[:5])}")
                print(f"   Текст: {result.comment_text[:200]}{'...' if len(result.comment_text) > 200 else ''}")
