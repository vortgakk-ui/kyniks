import asyncio
import logging
import random
import sys
import os
import json
import time
import math
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.middlewares.logging import LoggingMiddleware
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ParseMode
from aiogram.utils import executor
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup

# ================ СИСТЕМА КОНФИГУРАЦИИ ================
class Config:
    """Класс для управления конфигурацией"""
    
    CONFIG_FILE = "bot_config.json"
    
    @classmethod
    def load(cls):
        """Загрузка конфигурации из файла"""
        default_config = {
            "BOT_TOKEN": "7946882326:AAHdxc7AZljVjEb5YnrYplAroyS1fbJuPV0",
            "BOARD_SIZE": 4,
            "DIFFICULTY_LEVELS": {
                "easy": 2,
                "medium": 4,
                "hard": 8
            },
            "STICKERS": {
                "start": "CAACAgIAAxkBAAEBUzlf-7VNZcRIaxmIINoWcV_hN_SgbAACAgAD6z7_IDrBgmTnh-YrGwQ",
                "win": "CAACAgIAAxkBAAEBU0Ff-7WvV5e0gKvP3dC98a4Lv0inVAACDQAD6z7_IDcZRqAr8zBdGwQ",
                "explosion": "CAACAgIAAxkBAAEBU0Nf-7W2S2iG_NyM7oOV-0MufegJcAACFQAD6z7_IDaQlVqR9UakGwQ",
                "crash": "CAACAgIAAxkBAAEBU0Nf-7W2S2iG_NyM7oOV-0MufegJcAACFQAD6z7_IDaQlVqR9UakGwQ",
                "chips": "CAACAgIAAxkBAAEBU0Nf-7W2S2iG_NyM7oOV-0MufegJcAACFQAD6z7_IDaQlVqR9UakGwQ",
                "top": "CAACAgIAAxkBAAEBU0Nf-7W2S2iG_NyM7oOV-0MufegJcAACFQAD6z7_IDaQlVqR9UakGwQ",
                "admin": "CAACAgIAAxkBAAEBU0Nf-7W2S2iG_NyM7oOV-0MufegJcAACFQAD6z7_IDaQlVqR9UakGwQ"
            },
            "ADMIN_IDS": [],  # ID администраторов бота
            "STATS_ENABLED": True,  # Включить сбор статистики
            "TOP_SETTINGS": {
                "top_count": 10,  # Количество мест в топе
                "update_interval": 3600,  # Интервал обновления в секундах (1 час)
                "cache_time": 300  # Время кэширования топа в секундах (5 минут)
            },
            "CRASH_SETTINGS": {
                "min_multiplier": 1.0,
                "max_multiplier": 10000.0,
                "house_edge": 0.05,  # 5% преимущество казино
                "min_bet": 1,
                "max_bet": 1000,
                "start_balance": 1000  # Начальный баланс для новых игроков
            },
            "CHIPS_SETTINGS": {
                "colors": {
                    "red": {
                        "name": "🔴 Красный",
                        "multiplier": 2.0,
                        "chance": 50.0,
                        "emoji": "🔴"
                    },
                    "blue": {
                        "name": "🔵 Синий",
                        "multiplier": 2.0,
                        "chance": 38.5,
                        "emoji": "🔵"
                    },
                    "gold": {
                        "name": "🌟 Золотой",
                        "multiplier": 7.8,
                        "chance": 11.5,
                        "emoji": "🌟"
                    }
                },
                "min_bet": 1,
                "max_bet": 1000,
                "start_balance": 1000
            }
        }
        
        try:
            if os.path.exists(cls.CONFIG_FILE):
                with open(cls.CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # Обновляем только существующие ключи
                    for key in default_config:
                        if key not in config:
                            config[key] = default_config[key]
                    return config
            else:
                # Создаем файл с конфигурацией по умолчанию
                with open(cls.CONFIG_FILE, 'w', encoding='utf-8') as f:
                    json.dump(default_config, f, ensure_ascii=False, indent=4)
                return default_config
        except Exception as e:
            logging.error(f"Ошибка загрузки конфигурации: {e}")
            return default_config
    
    @classmethod
    def save(cls, config):
        """Сохранение конфигурации в файл"""
        try:
            with open(cls.CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=4)
            return True
        except Exception as e:
            logging.error(f"Ошибка сохранения конфигурации: {e}")
            return False

# ================ СИСТЕМА ЛОГИРОВАНИЯ ================
class Logger:
    """Расширенная система логирования"""
    
    LOG_FILE = "bot.log"
    ERROR_FILE = "errors.log"
    
    @classmethod
    def setup(cls):
        """Настройка логирования"""
        # Создаем форматтер для логов
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Логирование в файл
        file_handler = logging.FileHandler(cls.LOG_FILE, encoding='utf-8')
        file_handler.setFormatter(formatter)
        file_handler.setLevel(logging.INFO)
        
        # Логирование ошибок в отдельный файл
        error_handler = logging.FileHandler(cls.ERROR_FILE, encoding='utf-8')
        error_handler.setFormatter(formatter)
        error_handler.setLevel(logging.ERROR)
        
        # Логирование в консоль
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(logging.INFO)
        
        # Настраиваем корневой логгер
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(error_handler)
        root_logger.addHandler(console_handler)
        
        return root_logger

# ================ СИСТЕМА ТОП (ЛИДЕРБОРД) ================
class TopSystem:
    """Система топ-лидеров"""
    
    TOP_FILE = "top_data.json"
    
    def __init__(self):
        self.top_data = self.load()
        self.last_update = 0
        self.cached_top = None
        self.cached_time = 0
    
    def load(self):
        """Загрузка данных топа"""
        try:
            if os.path.exists(self.TOP_FILE):
                with open(self.TOP_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return {
                    "by_balance": [],  # Топ по балансу
                    "by_wins": [],      # Топ по победам
                    "by_multiplier": [], # Топ по множителю
                    "by_crash_wins": [], # Топ по победам в Crash
                    "by_chips_wins": [], # Топ по победам в Chips
                    "last_updated": datetime.now().isoformat()
                }
        except Exception as e:
            logging.error(f"Ошибка загрузки топа: {e}")
            return {}
    
    def save(self):
        """Сохранение данных топа"""
        try:
            self.top_data["last_updated"] = datetime.now().isoformat()
            with open(self.TOP_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.top_data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            logging.error(f"Ошибка сохранения топа: {e}")
    
    def update_top(self, stats_data):
        """Обновление топа на основе статистики"""
        users = stats_data.get("users", {})
        
        # Собираем данные для топа
        balance_list = []
        wins_list = []
        multiplier_list = []
        crash_wins_list = []
        chips_wins_list = []
        
        for user_id, user_data in users.items():
            username = user_data.get("username", "Unknown")
            if not username:
                username = user_data.get("first_name", "Player")
            
            balance = user_data.get("balance", 0)
            wins = user_data.get("wins", 0)
            biggest_multiplier = user_data.get("biggest_multiplier", 1.0)
            crash_wins = user_data.get("crash_wins", 0)
            chips_wins = user_data.get("chips_wins", 0)
            
            balance_list.append({
                "user_id": user_id,
                "username": username,
                "value": balance
            })
            
            wins_list.append({
                "user_id": user_id,
                "username": username,
                "value": wins
            })
            
            multiplier_list.append({
                "user_id": user_id,
                "username": username,
                "value": biggest_multiplier
            })
            
            crash_wins_list.append({
                "user_id": user_id,
                "username": username,
                "value": crash_wins
            })
            
            chips_wins_list.append({
                "user_id": user_id,
                "username": username,
                "value": chips_wins
            })
        
        # Сортируем и берем топ
        top_count = config["TOP_SETTINGS"]["top_count"]
        
        self.top_data["by_balance"] = sorted(balance_list, key=lambda x: x["value"], reverse=True)[:top_count]
        self.top_data["by_wins"] = sorted(wins_list, key=lambda x: x["value"], reverse=True)[:top_count]
        self.top_data["by_multiplier"] = sorted(multiplier_list, key=lambda x: x["value"], reverse=True)[:top_count]
        self.top_data["by_crash_wins"] = sorted(crash_wins_list, key=lambda x: x["value"], reverse=True)[:top_count]
        self.top_data["by_chips_wins"] = sorted(chips_wins_list, key=lambda x: x["value"], reverse=True)[:top_count]
        
        self.save()
        self.last_update = time.time()
        self.cached_top = None
    
    def get_top_text(self, top_type="balance"):
        """Получение текста топа"""
        # Проверяем кэш
        current_time = time.time()
        if self.cached_top and current_time - self.cached_time < config["TOP_SETTINGS"]["cache_time"]:
            return self.cached_top.get(top_type, "Нет данных")
        
        # Формируем текст топа
        if top_type == "balance":
            title = "💰 ТОП ПО БАЛАНСУ"
            data = self.top_data.get("by_balance", [])
            emoji = "💰"
        elif top_type == "wins":
            title = "🏆 ТОП ПО ПОБЕДАМ"
            data = self.top_data.get("by_wins", [])
            emoji = "🏆"
        elif top_type == "multiplier":
            title = "📈 ТОП ПО МНОЖИТЕЛЮ"
            data = self.top_data.get("by_multiplier", [])
            emoji = "🎯"
        elif top_type == "crash_wins":
            title = "💥 ТОП ПО CRASH"
            data = self.top_data.get("by_crash_wins", [])
            emoji = "📈"
        elif top_type == "chips_wins":
            title = "🎨 ТОП ПО ФИШКАМ"
            data = self.top_data.get("by_chips_wins", [])
            emoji = "🎲"
        else:
            return "Неизвестный тип топа"
        
        if not data:
            return f"{title}\n\n📊 Пока нет данных для топа"
        
        text = f"{title}\n\n"
        
        for i, item in enumerate(data, 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "👤"
            
            # Форматируем значение
            if top_type == "multiplier":
                value_str = f"{item['value']}x"
            else:
                value_str = str(item['value'])
            
            username = item['username']
            if len(username) > 15:
                username = username[:12] + "..."
            
            text += f"{medal} <b>{i}.</b> {username} — {emoji} {value_str}\n"
        
        text += f"\n🔄 Обновлено: {datetime.now().strftime('%H:%M:%S')}"
        
        # Кэшируем
        if not self.cached_top:
            self.cached_top = {}
        self.cached_top[top_type] = text
        self.cached_time = current_time
        
        return text
    
    async def auto_update(self, stats):
        """Автоматическое обновление топа"""
        while True:
            try:
                if stats:
                    self.update_top(stats.stats)
                    logging.info("🔄 Топ автоматически обновлен")
                await asyncio.sleep(config["TOP_SETTINGS"]["update_interval"])
            except Exception as e:
                logging.error(f"Ошибка автообновления топа: {e}")
                await asyncio.sleep(60)

# ================ СИСТЕМА СТАТИСТИКИ ================
class Statistics:
    """Система сбора статистики"""
    
    STATS_FILE = "statistics.json"
    
    def __init__(self):
        self.stats = self.load()
    
    def load(self):
        """Загрузка статистики из файла"""
        try:
            if os.path.exists(self.STATS_FILE):
                with open(self.STATS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return {
                    "total_users": 0,
                    "total_games": 0,
                    "total_wins": 0,
                    "total_losses": 0,
                    "total_crash_games": 0,
                    "total_crash_wins": 0,
                    "total_crash_losses": 0,
                    "total_chips_games": 0,
                    "total_chips_wins": 0,
                    "total_chips_losses": 0,
                    "biggest_multiplier": 1.0,
                    "biggest_win": 0,
                    "users": {},
                    "daily_stats": {},
                    "last_reset": datetime.now().strftime("%Y-%m-%d")
                }
        except Exception as e:
            logging.error(f"Ошибка загрузки статистики: {e}")
            return {}
    
    def save(self):
        """Сохранение статистики в файл"""
        try:
            with open(self.STATS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.stats, f, ensure_ascii=False, indent=4)
        except Exception as e:
            logging.error(f"Ошибка сохранения статистики: {e}")
    
    def update_user(self, user_id, username, first_name):
        """Обновление статистики пользователя"""
        user_id = str(user_id)
        today = datetime.now().strftime("%Y-%m-%d")
        
        if user_id not in self.stats["users"]:
            self.stats["users"][user_id] = {
                "username": username if username else first_name,
                "first_name": first_name,
                "games_played": 0,
                "wins": 0,
                "losses": 0,
                "crash_games": 0,
                "crash_wins": 0,
                "crash_losses": 0,
                "chips_games": 0,
                "chips_wins": 0,
                "chips_losses": 0,
                "balance": 1000,
                "total_bet": 0,
                "total_win": 0,
                "biggest_multiplier": 1.0,
                "first_seen": today,
                "last_seen": today
            }
            self.stats["total_users"] = len(self.stats["users"])
        else:
            if username:
                self.stats["users"][user_id]["username"] = username
            
            # Обновляем все необходимые поля
            user_data = self.stats["users"][user_id]
            fields_to_check = {
                "balance": 1000,
                "crash_games": 0,
                "crash_wins": 0,
                "crash_losses": 0,
                "chips_games": 0,
                "chips_wins": 0,
                "chips_losses": 0,
                "total_bet": 0,
                "total_win": 0,
                "biggest_multiplier": 1.0
            }
            
            for field, default_value in fields_to_check.items():
                if field not in user_data:
                    user_data[field] = default_value
        
        # Обновляем дату последнего визита
        self.stats["users"][user_id]["last_seen"] = today
        
        # Обновляем дневную статистику
        if today not in self.stats["daily_stats"]:
            self.stats["daily_stats"][today] = {
                "users": 0,
                "games": 0,
                "wins": 0,
                "losses": 0,
                "crash_games": 0,
                "crash_wins": 0,
                "crash_losses": 0,
                "chips_games": 0,
                "chips_wins": 0,
                "chips_losses": 0
            }
        
        self.save()
    
    def add_game(self, user_id, game_type="mines", won=False, bet=0, win_amount=0, multiplier=1.0):
        """Добавление игры в статистику"""
        user_id = str(user_id)
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Общая статистика
        self.stats["total_games"] += 1
        if won:
            self.stats["total_wins"] += 1
        else:
            self.stats["total_losses"] += 1
        
        # Статистика по типу игры
        if game_type == "crash":
            self.stats["total_crash_games"] = self.stats.get("total_crash_games", 0) + 1
            if won:
                self.stats["total_crash_wins"] = self.stats.get("total_crash_wins", 0) + 1
                if multiplier > self.stats.get("biggest_multiplier", 1.0):
                    self.stats["biggest_multiplier"] = multiplier
                if win_amount > self.stats.get("biggest_win", 0):
                    self.stats["biggest_win"] = win_amount
            else:
                self.stats["total_crash_losses"] = self.stats.get("total_crash_losses", 0) + 1
        
        elif game_type == "chips":
            self.stats["total_chips_games"] = self.stats.get("total_chips_games", 0) + 1
            if won:
                self.stats["total_chips_wins"] = self.stats.get("total_chips_wins", 0) + 1
                if multiplier > self.stats.get("biggest_multiplier", 1.0):
                    self.stats["biggest_multiplier"] = multiplier
                if win_amount > self.stats.get("biggest_win", 0):
                    self.stats["biggest_win"] = win_amount
            else:
                self.stats["total_chips_losses"] = self.stats.get("total_chips_losses", 0) + 1
        
        # Статистика пользователя
        if user_id in self.stats["users"]:
            self.stats["users"][user_id]["games_played"] += 1
            if won:
                self.stats["users"][user_id]["wins"] += 1
            else:
                self.stats["users"][user_id]["losses"] += 1
            
            if game_type == "crash":
                self.stats["users"][user_id]["crash_games"] += 1
                if won:
                    self.stats["users"][user_id]["crash_wins"] += 1
                    self.stats["users"][user_id]["balance"] += win_amount
                    self.stats["users"][user_id]["total_win"] += win_amount
                    if multiplier > self.stats["users"][user_id]["biggest_multiplier"]:
                        self.stats["users"][user_id]["biggest_multiplier"] = multiplier
                else:
                    self.stats["users"][user_id]["crash_losses"] += 1
                    self.stats["users"][user_id]["balance"] -= bet
                
                self.stats["users"][user_id]["total_bet"] += bet
            
            elif game_type == "chips":
                self.stats["users"][user_id]["chips_games"] += 1
                if won:
                    self.stats["users"][user_id]["chips_wins"] += 1
                    self.stats["users"][user_id]["balance"] += win_amount
                    self.stats["users"][user_id]["total_win"] += win_amount
                    if multiplier > self.stats["users"][user_id]["biggest_multiplier"]:
                        self.stats["users"][user_id]["biggest_multiplier"] = multiplier
                else:
                    self.stats["users"][user_id]["chips_losses"] += 1
                    self.stats["users"][user_id]["balance"] -= bet
                
                self.stats["users"][user_id]["total_bet"] += bet
        
        # Дневная статистика
        if today in self.stats["daily_stats"]:
            self.stats["daily_stats"][today]["games"] += 1
            if won:
                self.stats["daily_stats"][today]["wins"] += 1
            else:
                self.stats["daily_stats"][today]["losses"] += 1
            
            if game_type == "crash":
                self.stats["daily_stats"][today]["crash_games"] = self.stats["daily_stats"][today].get("crash_games", 0) + 1
                if won:
                    self.stats["daily_stats"][today]["crash_wins"] = self.stats["daily_stats"][today].get("crash_wins", 0) + 1
                else:
                    self.stats["daily_stats"][today]["crash_losses"] = self.stats["daily_stats"][today].get("crash_losses", 0) + 1
            
            elif game_type == "chips":
                self.stats["daily_stats"][today]["chips_games"] = self.stats["daily_stats"][today].get("chips_games", 0) + 1
                if won:
                    self.stats["daily_stats"][today]["chips_wins"] = self.stats["daily_stats"][today].get("chips_wins", 0) + 1
                else:
                    self.stats["daily_stats"][today]["chips_losses"] = self.stats["daily_stats"][today].get("chips_losses", 0) + 1
        
        self.save()
    
    def get_balance(self, user_id):
        """Получение баланса пользователя"""
        user_id = str(user_id)
        if user_id in self.stats["users"]:
            return self.stats["users"][user_id].get("balance", 1000)
        return 1000
    
    def update_balance(self, user_id, amount):
        """Обновление баланса пользователя"""
        user_id = str(user_id)
        if user_id in self.stats["users"]:
            self.stats["users"][user_id]["balance"] = amount
            self.save()
    
    def get_user_info(self, user_id):
        """Получение полной информации о пользователе"""
        user_id = str(user_id)
        if user_id in self.stats["users"]:
            return self.stats["users"][user_id]
        return None
    
    def get_all_users(self):
        """Получение всех пользователей"""
        return self.stats.get("users", {})

# ================ СИСТЕМА БАЗЫ ДАННЫХ ================
class Database:
    """Простая система хранения данных"""
    
    DATA_FILE = "bot_data.json"
    
    def __init__(self):
        self.data = self.load()
    
    def load(self):
        """Загрузка данных из файла"""
        try:
            if os.path.exists(self.DATA_FILE):
                with open(self.DATA_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return {
                    "users": {},
                    "games": {},
                    "crash_games": {},
                    "chips_games": {},
                    "settings": {}
                }
        except Exception as e:
            logging.error(f"Ошибка загрузки данных: {e}")
            return {}
    
    def save(self):
        """Сохранение данных в файл"""
        try:
            with open(self.DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            logging.error(f"Ошибка сохранения данных: {e}")
    
    def get_user(self, user_id):
        """Получение данных пользователя"""
        return self.data["users"].get(str(user_id), {})
    
    def set_user(self, user_id, data):
        """Сохранение данных пользователя"""
        self.data["users"][str(user_id)] = data
        self.save()
    
    def save_crash_game(self, game_id, game_data):
        """Сохранение игры Crash"""
        self.data["crash_games"][game_id] = game_data
        self.save()
    
    def save_chips_game(self, game_id, game_data):
        """Сохранение игры Chips"""
        self.data["chips_games"][game_id] = game_data
        self.save()

# ================ СИСТЕМА СОСТОЯНИЙ ================
class GameStates(StatesGroup):
    """Состояния игры для FSM"""
    waiting_for_difficulty = State()
    playing_mines = State()
    game_over = State()
    waiting_crash_bet = State()
    crash_playing = State()
    waiting_chips_bet = State()
    waiting_chips_color = State()

# Административные состояния
class AdminStates(StatesGroup):
    """Состояния для административной панели"""
    waiting_user_id = State()
    waiting_balance_amount = State()
    waiting_broadcast_message = State()
    waiting_setting_key = State()
    waiting_setting_value = State()
    waiting_search_user = State()

# ================ КЛАСС ИГРЫ MINES ================
class MinesGame:
    """Класс игры в сапера"""
    
    def __init__(self, mines_count, user_id=None):
        self.user_id = user_id
        self.mines_count = mines_count
        self.board = [[0 for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        self.opened = [[False for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        self.game_over = False
        self.won = False
        self.start_time = datetime.now()
        self._place_mines()
        self._calculate_numbers()
    
    def _place_mines(self):
        """Размещение мин на поле"""
        positions = random.sample(range(BOARD_SIZE * BOARD_SIZE), self.mines_count)
        for pos in positions:
            row = pos // BOARD_SIZE
            col = pos % BOARD_SIZE
            self.board[row][col] = -1
    
    def _calculate_numbers(self):
        """Расчет чисел вокруг мин"""
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                if self.board[row][col] == -1:
                    continue
                
                mines_around = 0
                for dr in [-1, 0, 1]:
                    for dc in [-1, 0, 1]:
                        if dr == 0 and dc == 0:
                            continue
                        r, c = row + dr, col + dc
                        if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == -1:
                            mines_around += 1
                
                self.board[row][col] = mines_around
    
    def open_cell(self, row, col):
        """Открытие клетки"""
        if self.game_over or self.won or self.opened[row][col]:
            return True
        
        self.opened[row][col] = True
        
        if self.board[row][col] == -1:
            self.game_over = True
            return False
        
        self.check_win()
        return True
    
    def check_win(self):
        """Проверка на победу"""
        opened_count = 0
        for row in self.opened:
            opened_count += sum(row)
        total_cells = BOARD_SIZE * BOARD_SIZE
        if opened_count == total_cells - self.mines_count:
            self.won = True
    
    def get_board_keyboard(self):
        """Создание inline-клавиатуры игрового поля"""
        keyboard = []
        for row in range(BOARD_SIZE):
            row_buttons = []
            for col in range(BOARD_SIZE):
                if self.opened[row][col]:
                    if self.board[row][col] == -1:
                        text = '💣'
                    elif self.board[row][col] == 0:
                        text = '⬜'
                    else:
                        text = str(self.board[row][col])
                else:
                    text = '⬛'
                
                callback = f'open_{row}_{col}' if not self.game_over and not self.won else 'game_over'
                row_buttons.append(InlineKeyboardButton(text, callback_data=callback))
            keyboard.append(row_buttons)
        
        # Добавляем кнопку новой игры
        if self.game_over or self.won:
            keyboard.append([InlineKeyboardButton("🔄 Новая игра", callback_data="new_game_mines")])
        
        return InlineKeyboardMarkup(inline_keyboard=keyboard)

# ================ КЛАСС ИГРЫ CRASH ================
class CrashGame:
    """Класс игры Crash"""
    
    def __init__(self, user_id, bet_amount):
        self.user_id = user_id
        self.bet_amount = bet_amount
        self.multiplier = 1.0
        self.crash_point = self._generate_crash_point()
        self.is_running = False
        self.is_crashed = False
        self.cashed_out = False
        self.start_time = None
        self.game_id = f"crash_{user_id}_{int(time.time())}"
    
    def _generate_crash_point(self) -> float:
        """Генерация точки краша с преимуществом казино"""
        house_edge = config["CRASH_SETTINGS"]["house_edge"]
        e = random.random()
        
        crash = 0.99 / (1 - e)
        crash = crash * (1 - house_edge)
        crash = max(config["CRASH_SETTINGS"]["min_multiplier"], 
                   min(config["CRASH_SETTINGS"]["max_multiplier"], crash))
        
        return round(crash, 2)
    
    async def start_game(self):
        """Запуск игры"""
        self.is_running = True
        self.start_time = time.time()
        self.multiplier = 1.0
        
        asyncio.create_task(self._run_game())
    
    async def _run_game(self):
        """Основной игровой процесс"""
        start_time = time.time()
        
        while self.is_running and not self.is_crashed and not self.cashed_out:
            elapsed = time.time() - start_time
            self.multiplier = round(1.0 + (elapsed * 1.5) ** 1.2, 2)
            
            if self.multiplier >= self.crash_point:
                self.is_crashed = True
                self.is_running = False
                break
            
            await asyncio.sleep(0.1)
        
        if self.is_crashed and not self.cashed_out:
            self.is_running = False
    
    def cash_out(self):
        """Вывод денег"""
        if self.is_running and not self.is_crashed and not self.cashed_out:
            self.cashed_out = True
            self.is_running = False
            return True
        return False
    
    def get_current_multiplier(self):
        """Получение текущего множителя"""
        return self.multiplier
    
    def get_win_amount(self):
        """Получение суммы выигрыша"""
        if self.cashed_out:
            return round(self.bet_amount * self.multiplier, 2)
        return 0

# ================ КЛАСС ИГРЫ CHIPS ================
class ChipsGame:
    """Класс игры Фишки"""
    
    def __init__(self, user_id, bet_amount):
        self.user_id = user_id
        self.bet_amount = bet_amount
        self.selected_color = None
        self.result = None
        self.game_id = f"chips_{user_id}_{int(time.time())}"
        self.colors = config["CHIPS_SETTINGS"]["colors"]
    
    def spin(self):
        """Генерация результата"""
        rand = random.random() * 100
        
        if rand < self.colors["red"]["chance"]:
            self.result = "red"
        elif rand < self.colors["red"]["chance"] + self.colors["blue"]["chance"]:
            self.result = "blue"
        else:
            self.result = "gold"
        
        return self.result
    
    def check_win(self, selected_color):
        """Проверка выигрыша"""
        self.selected_color = selected_color
        result = self.spin()
        
        if selected_color == result:
            multiplier = self.colors[result]["multiplier"]
            win_amount = round(self.bet_amount * multiplier, 2)
            return True, result, multiplier, win_amount
        else:
            return False, result, self.colors[result]["multiplier"], 0
    
    def get_color_emoji(self, color):
        """Получение эмодзи цвета"""
        return self.colors[color]["emoji"]
    
    def get_color_name(self, color):
        """Получение названия цвета"""
        return self.colors[color]["name"]

# ================ СИСТЕМА ПОЛЕЗНЫХ КОМАНД ================
class UsefulCommands:
    """Класс с полезными командами для бота"""
    
    @staticmethod
    async def cmd_help(message: types.Message, stats, top_system):
        """Команда помощи"""
        user_id = message.from_user.id
        username = message.from_user.username
        first_name = message.from_user.first_name
        
        # Обновляем статистику пользователя
        if config["STATS_ENABLED"]:
            stats.update_user(user_id, username, first_name)
        
        # Получаем баланс
        balance = stats.get_balance(user_id)
        
        text = f"""
🎮 <b>Добро пожаловать в игровой бот!</b>

💰 Ваш баланс: <code>{balance}</code> монет

📋 <b>Доступные команды:</b>

🎲 <b>ИГРЫ:</b>
/mines - Игра Сапер (классическая)
/crash - Игра Crash (на множитель)
/chips - Игра Фишки (цветные ставки)

📊 <b>СТАТИСТИКА:</b>
/stats - Моя статистика
/top - Топ игроков (баланс)
/top_wins - Топ по победам
/top_multiplier - Топ по множителю
/top_crash - Топ в Crash
/top_chips - Топ в Chips

💎 <b>ПОЛЕЗНОЕ:</b>
/balance - Мой баланс
/rules - Правила игр
/faq - Часто задаваемые вопросы
/support - Поддержка
/daily - Ежедневный бонус
/referral - Реферальная система

⚙️ <b>ДРУГОЕ:</b>
/help - Эта справка
/about - О боте
/feedback - Оставить отзыв

🎁 <b>Ежедневный бонус:</b> /daily

👑 <b>Админ-панель:</b> /admin (только для администраторов)

<i>Играйте ответственно и удачи!</i>
        """
        
        # Создаем клавиатуру
        keyboard = InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            InlineKeyboardButton("🎮 Игры", callback_data="menu_games"),
            InlineKeyboardButton("📊 Статистика", callback_data="menu_stats")
        )
        keyboard.add(
            InlineKeyboardButton("💰 Баланс", callback_data="menu_balance"),
            InlineKeyboardButton("🎁 Бонус", callback_data="menu_daily")
        )
        keyboard.add(
            InlineKeyboardButton("📋 Правила", callback_data="menu_rules"),
            InlineKeyboardButton("❓ FAQ", callback_data="menu_faq")
        )
        
        await message.reply(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    @staticmethod
    async def cmd_balance(message: types.Message, stats):
        """Команда просмотра баланса"""
        user_id = message.from_user.id
        username = message.from_user.username
        first_name = message.from_user.first_name
        
        # Обновляем статистику пользователя
        if config["STATS_ENABLED"]:
            stats.update_user(user_id, username, first_name)
        
        balance = stats.get_balance(user_id)
        user_info = stats.get_user_info(user_id)
        
        text = f"""
💰 <b>Ваш баланс</b>

💵 Текущий баланс: <code>{balance}</code> монет

📊 <b>Статистика:</b>
🎮 Игр сыграно: {user_info.get('games_played', 0) if user_info else 0}
🏆 Побед: {user_info.get('wins', 0) if user_info else 0}
💔 Поражений: {user_info.get('losses', 0) if user_info else 0}
📈 Лучший множитель: {user_info.get('biggest_multiplier', 1.0)}x

💎 <b>Как заработать:</b>
• Играйте в игры /mines, /crash, /chips
• Получайте ежедневный бонус /daily
• Приглашайте друзей /referral
        """
        
        keyboard = InlineKeyboardMarkup()
        keyboard.add(
            InlineKeyboardButton("🎮 Играть в Mines", callback_data="play_mines"),
            InlineKeyboardButton("📈 Играть в Crash", callback_data="play_crash")
        )
        keyboard.add(
            InlineKeyboardButton("🎲 Играть в Chips", callback_data="play_chips"),
            InlineKeyboardButton("🎁 Ежедневный бонус", callback_data="daily_bonus")
        )
        
        await message.reply(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    @staticmethod
    async def cmd_rules(message: types.Message, stats):
        """Правила игр"""
        user_id = message.from_user.id
        username = message.from_user.username
        first_name = message.from_user.first_name
        
        # Обновляем статистику пользователя
        if config["STATS_ENABLED"]:
            stats.update_user(user_id, username, first_name)
        
        text = """
📋 <b>ПРАВИЛА ИГР</b>

🎮 <b>MINES (Сапер)</b>
• Открывайте клетки, избегая мин
• Найдите все безопасные клетки для победы
• Сложность влияет на количество мин
• Easy: 2 мины | Medium: 4 мины | Hard: 8 мин
• Ставка определяется автоматически

📈 <b>CRASH (Множитель)</b>
• Сделайте ставку и ждите роста множителя
• Заберите деньги до краша
• Чем выше множитель, тем больше выигрыш
• Минимальная ставка: 1 монета
• Максимальная ставка: 1000 монет

🎲 <b>CHIPS (Фишки)</b>
• Выберите цвет фишки и сделайте ставку
• Красный 🔴: множитель 2x (шанс 50%)
• Синий 🔵: множитель 2x (шанс 38.5%)
• Золотой 🌟: множитель 7.8x (шанс 11.5%)
• Минимальная ставка: 1 монета
• Максимальная ставка: 1000 монет

💰 <b>БОНУСЫ</b>
• Ежедневный бонус: +100 монет каждые 24 часа
• Реферальная система: +50 монет за друга

<i>Играйте ответственно!</i>
        """
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            InlineKeyboardButton("🎮 Mines", callback_data="play_mines"),
            InlineKeyboardButton("📈 Crash", callback_data="play_crash")
        )
        keyboard.add(
            InlineKeyboardButton("🎲 Chips", callback_data="play_chips"),
            InlineKeyboardButton("💰 Баланс", callback_data="menu_balance")
        )
        
        await message.reply(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    @staticmethod
    async def cmd_faq(message: types.Message, stats):
        """Часто задаваемые вопросы"""
        user_id = message.from_user.id
        username = message.from_user.username
        first_name = message.from_user.first_name
        
        # Обновляем статистику пользователя
        if config["STATS_ENABLED"]:
            stats.update_user(user_id, username, first_name)
        
        text = """
❓ <b>ЧАСТО ЗАДАВАЕМЫЕ ВОПРОСЫ</b>

<b>1. Как начать играть?</b>
Используйте команды /mines, /crash или /chips для начала игры.

<b>2. Откуда берутся монеты?</b>
• Ежедневный бонус: /daily
• Выигрыши в играх
• Приглашение друзей: /referral

<b>3. Как работает Crash?</b>
Вы делаете ставку и наблюдаете за ростом множителя. 
Нужно успеть забрать деньги до того, как игра "крашнется".

<b>4. Что такое фишки?</b>
Это игра на цветах. Выбираете цвет и получаете 
выигрыш в зависимости от выпавшего цвета.

<b>5. Почему я проиграл?</b>
Все игры основаны на случайности. Шансы прописаны 
в правилах (/rules). Играйте ответственно!

<b>6. Как связаться с поддержкой?</b>
Используйте команду /support или напишите администратору.

<b>7. Как стать администратором?</b>
Свяжитесь с создателем бота для получения прав.
        """
        
        await message.reply(text, parse_mode=ParseMode.HTML)
    
    @staticmethod
    async def cmd_support(message: types.Message, stats):
        """Поддержка"""
        user_id = message.from_user.id
        username = message.from_user.username
        first_name = message.from_user.first_name
        
        # Обновляем статистику пользователя
        if config["STATS_ENABLED"]:
            stats.update_user(user_id, username, first_name)
        
        text = """
📞 <b>ПОДДЕРЖКА</b>

По всем вопросам обращайтесь к администратору:

👤 <b>Администратор:</b> @username_admin
📧 <b>Email:</b> support@example.com
💬 <b>Чат:</b> @chat_link

<b>Часы работы:</b>
Пн-Пт: 10:00 - 22:00 МСК
Сб-Вс: 12:00 - 20:00 МСК

<b>Если у вас проблемы:</b>
1. Проверьте баланс /balance
2. Прочитайте FAQ /faq
3. Свяжитесь с поддержкой

Мы ответим в течение 24 часов!
        """
        
        keyboard = InlineKeyboardMarkup()
        keyboard.add(
            InlineKeyboardButton("📋 FAQ", callback_data="menu_faq"),
            InlineKeyboardButton("📝 Оставить отзыв", callback_data="feedback")
        )
        
        await message.reply(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    @staticmethod
    async def cmd_daily(message: types.Message, stats, db):
        """Ежедневный бонус"""
        user_id = str(message.from_user.id)
        username = message.from_user.username
        first_name = message.from_user.first_name
        
        # Обновляем статистику пользователя
        if config["STATS_ENABLED"]:
            stats.update_user(user_id, username, first_name)
        
        # Получаем данные пользователя
        user_data = db.get_user(user_id)
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Проверяем, получал ли бонус сегодня
        last_bonus = user_data.get("last_bonus", "")
        bonus_amount = 100  # Сумма бонуса
        
        if last_bonus == today:
            text = """
🎁 <b>Ежедневный бонус</b>

❌ Вы уже получили бонус сегодня!

⏰ Приходите завтра за новым бонусом!
Следующий бонус будет доступен через 24 часа.
            """
        else:
            # Начисляем бонус
            current_balance = stats.get_balance(user_id)
            new_balance = current_balance + bonus_amount
            stats.update_balance(user_id, new_balance)
            
            # Сохраняем дату получения бонуса
            user_data["last_bonus"] = today
            db.set_user(user_id, user_data)
            
            text = f"""
🎁 <b>Ежедневный бонус получен!</b>

✅ Вам начислено: <code>{bonus_amount}</code> монет
💰 Текущий баланс: <code>{new_balance}</code> монет

⏰ Следующий бонус будет доступен завтра!

🎮 <b>Удачной игры!</b>
            """
        
        keyboard = InlineKeyboardMarkup()
        keyboard.add(
            InlineKeyboardButton("🎮 Играть в Mines", callback_data="play_mines"),
            InlineKeyboardButton("💰 Баланс", callback_data="menu_balance")
        )
        
        await message.reply(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    @staticmethod
    async def cmd_referral(message: types.Message, stats, db):
        """Реферальная система"""
        user_id = str(message.from_user.id)
        username = message.from_user.username
        first_name = message.from_user.first_name
        
        # Обновляем статистику пользователя
        if config["STATS_ENABLED"]:
            stats.update_user(user_id, username, first_name)
        
        # Получаем данные пользователя
        user_data = db.get_user(user_id)
        
        # Генерируем реферальный код
        if "referral_code" not in user_data:
            code = hashlib.md5(f"{user_id}_{time.time()}".encode()).hexdigest()[:8]
            user_data["referral_code"] = code
            db.set_user(user_id, user_data)
        
        referral_code = user_data["referral_code"]
        bot_username = (await message.bot.me).username
        referral_link = f"https://t.me/{bot_username}?start=ref_{referral_code}"
        
        referrals = user_data.get("referrals", [])
        referral_bonus = user_data.get("referral_bonus", 0)
        
        text = f"""
👥 <b>РЕФЕРАЛЬНАЯ СИСТЕМА</b>

Приглашайте друзей и получайте бонусы!

🔗 <b>Ваша реферальная ссылка:</b>
<code>{referral_link}</code>

📊 <b>Статистика:</b>
• Приглашено друзей: {len(referrals)}
• Заработано бонусов: {referral_bonus} монет

🎁 <b>Бонусы:</b>
• За каждого друга: +50 монет
• Друг также получает +50 монет

<i>Как это работает:</i>
1. Отправьте ссылку другу
2. Друг переходит и запускает бота
3. Оба получаете бонусы

📱 <b>Поделиться:</b>
Нажмите на ссылку выше, чтобы скопировать
        """
        
        keyboard = InlineKeyboardMarkup()
        keyboard.add(
            InlineKeyboardButton("📋 Скопировать ссылку", callback_data="copy_ref_link"),
            InlineKeyboardButton("💰 Баланс", callback_data="menu_balance")
        )
        
        await message.reply(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    @staticmethod
    async def cmd_about(message: types.Message):
        """О боте"""
        text = """
🤖 <b>О БОТЕ</b>

<b>Название:</b> Игровой бот
<b>Версия:</b> 2.0.0
<b>Тип:</b> Развлекательный игровой бот

<b>Игры:</b>
• Mines (Сапер)
• Crash (Множитель)
• Chips (Фишки)

<b>Особенности:</b>
✅ Система статистики
✅ Топ игроков
✅ Ежедневные бонусы
✅ Реферальная система
✅ Админ-панель
✅ Система баланса

<b>Разработчик:</b> @username_dev
<b>Дата создания:</b> 2024

<i>Играйте с удовольствием!</i>
        """
        
        await message.reply(text, parse_mode=ParseMode.HTML)
    
    @staticmethod
    async def cmd_feedback(message: types.Message, stats):
        """Оставить отзыв"""
        user_id = message.from_user.id
        username = message.from_user.username
        first_name = message.from_user.first_name
        
        # Обновляем статистику пользователя
        if config["STATS_ENABLED"]:
            stats.update_user(user_id, username, first_name)
        
        text = """
📝 <b>ОТЗЫВ И ПРЕДЛОЖЕНИЯ</b>

Мы ценим ваше мнение!

💬 Напишите ваш отзыв или предложение:
@username_admin

Или используйте команду /support

<b>За что можно поблагодарить:</b>
• За интересные игры
• За удобный интерфейс
• За быструю поддержку

<b>Что можно улучшить:</b>
• Добавить новые игры
• Улучшить дизайн
• Добавить функции

Спасибо, что играете с нами! ❤️
        """
        
        await message.reply(text, parse_mode=ParseMode.HTML)

# ================ ОБРАБОТЧИКИ КОЛБЭКОВ ДЛЯ ПОЛЕЗНЫХ КОМАНД ================
async def process_useful_callbacks(call: types.CallbackQuery, stats, top_system, db):
    """Обработка колбэков для полезных команд"""
    user_id = call.from_user.id
    
    if call.data == "menu_games":
        text = "🎮 <b>Выберите игру:</b>"
        keyboard = InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            InlineKeyboardButton("🎮 Mines", callback_data="play_mines"),
            InlineKeyboardButton("📈 Crash", callback_data="play_crash")
        )
        keyboard.add(
            InlineKeyboardButton("🎲 Chips", callback_data="play_chips"),
            InlineKeyboardButton("◀️ Назад", callback_data="back_to_help")
        )
        await call.message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    elif call.data == "menu_stats":
        text = "📊 <b>Статистика:</b>\n\nВыберите тип статистики:"
        keyboard = InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            InlineKeyboardButton("📊 Моя статистика", callback_data="my_stats"),
            InlineKeyboardButton("🏆 Топ по балансу", callback_data="top_balance")
        )
        keyboard.add(
            InlineKeyboardButton("📈 Топ по Crash", callback_data="top_crash"),
            InlineKeyboardButton("🎲 Топ по Chips", callback_data="top_chips")
        )
        keyboard.add(
            InlineKeyboardButton("◀️ Назад", callback_data="back_to_help")
        )
        await call.message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    elif call.data == "menu_balance":
        balance = stats.get_balance(user_id)
        user_info = stats.get_user_info(user_id)
        text = f"""
💰 <b>Ваш баланс</b>

💵 Текущий баланс: <code>{balance}</code> монет

📊 <b>Статистика:</b>
🎮 Игр сыграно: {user_info.get('games_played', 0) if user_info else 0}
🏆 Побед: {user_info.get('wins', 0) if user_info else 0}
💔 Поражений: {user_info.get('losses', 0) if user_info else 0}
📈 Лучший множитель: {user_info.get('biggest_multiplier', 1.0)}x
        """
        keyboard = InlineKeyboardMarkup()
        keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_help"))
        await call.message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    elif call.data == "menu_daily":
        # Проверяем и выдаем бонус
        user_data = db.get_user(user_id)
        today = datetime.now().strftime("%Y-%m-%d")
        last_bonus = user_data.get("last_bonus", "")
        
        if last_bonus == today:
            text = "❌ Вы уже получили бонус сегодня!"
        else:
            balance = stats.get_balance(user_id)
            new_balance = balance + 100
            stats.update_balance(user_id, new_balance)
            user_data["last_bonus"] = today
            db.set_user(user_id, user_data)
            text = f"✅ Бонус получен! +100 монет\n💰 Баланс: {new_balance}"
        
        keyboard = InlineKeyboardMarkup()
        keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_help"))
        await call.message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    elif call.data == "menu_rules":
        text = """
📋 <b>ПРАВИЛА ИГР</b>

🎮 <b>MINES</b>
• Открывайте клетки, избегая мин
• Easy: 2 мины | Medium: 4 | Hard: 8

📈 <b>CRASH</b>
• Ставка и рост множителя
• Заберите деньги до краша

🎲 <b>CHIPS</b>
• Выберите цвет
• Красный: 2x (50%)
• Синий: 2x (38.5%)
• Золотой: 7.8x (11.5%)
        """
        keyboard = InlineKeyboardMarkup()
        keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_help"))
        await call.message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    elif call.data == "menu_faq":
        text = """
❓ <b>FAQ</b>

<b>Как начать?</b> /mines, /crash, /chips
<b>Где монеты?</b> /daily, выигрыши
<b>Как работает Crash?</b> Забрать до краша
<b>Поддержка?</b> /support
        """
        keyboard = InlineKeyboardMarkup()
        keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_help"))
        await call.message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    elif call.data == "back_to_help":
        balance = stats.get_balance(user_id)
        text = f"""
🎮 <b>Полезные команды</b>

💰 Баланс: <code>{balance}</code> монет

/help - Все команды
/rules - Правила
/faq - Вопросы
/support - Поддержка
/daily - Бонус
        """
        keyboard = InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            InlineKeyboardButton("🎮 Игры", callback_data="menu_games"),
            InlineKeyboardButton("📊 Статистика", callback_data="menu_stats")
        )
        keyboard.add(
            InlineKeyboardButton("💰 Баланс", callback_data="menu_balance"),
            InlineKeyboardButton("🎁 Бонус", callback_data="menu_daily")
        )
        await call.message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)
    
    elif call.data == "copy_ref_link":
        await call.answer("Ссылка скопирована! Отправьте её друзьям.", show_alert=True)

# ================ ИНИЦИАЛИЗАЦИЯ ================
# Загружаем конфигурацию
config = Config.load()
BOARD_SIZE = config["BOARD_SIZE"]

# Настраиваем логирование
logger = Logger.setup()

# Создаем экземпляры классов
storage = MemoryStorage()
bot = Bot(token=config["BOT_TOKEN"])
dp = Dispatcher(bot, storage=storage)
dp.middleware.setup(LoggingMiddleware())

stats = Statistics()
db = Database()
top_system = TopSystem()

# ================ РЕГИСТРАЦИЯ КОМАНД ================
@dp.message_handler(commands=['start'])
async def start_command(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    # Обновляем статистику
    if config["STATS_ENABLED"]:
        stats.update_user(user_id, username, first_name)
    
    # Проверяем реферальный код
    args = message.get_args()
    if args and args.startswith("ref_"):
        referrer_code = args[4:]
        # Находим реферера по коду
        for uid, udata in db.data["users"].items():
            if udata.get("referral_code") == referrer_code and str(uid) != str(user_id):
                # Начисляем бонусы
                referrer_balance = stats.get_balance(uid)
                stats.update_balance(uid, referrer_balance + 50)
                # Добавляем реферала
                if "referrals" not in db.data["users"][uid]:
                    db.data["users"][uid]["referrals"] = []
                db.data["users"][uid]["referrals"].append(str(user_id))
                db.data["users"][uid]["referral_bonus"] = db.data["users"][uid].get("referral_bonus", 0) + 50
                db.save()
                
                # Начисляем бонус новому пользователю
                current_balance = stats.get_balance(user_id)
                stats.update_balance(user_id, current_balance + 50)
                break
    
    await message.reply_sticker(config["STICKERS"]["start"])
    await UsefulCommands.cmd_help(message, stats, top_system)

@dp.message_handler(commands=['mines'])
async def mines_command(message: types.Message):
    # Здесь будет логика игры Mines
    await message.reply("Игра Mines в разработке")

@dp.message_handler(commands=['crash'])
async def crash_command(message: types.Message):
    # Здесь будет логика игры Crash
    await message.reply("Игра Crash в разработке")

@dp.message_handler(commands=['chips'])
async def chips_command(message: types.Message):
    # Здесь будет логика игры Chips
    await message.reply("Игра Chips в разработке")

@dp.message_handler(commands=['stats'])
async def stats_command(message: types.Message):
    user_id = message.from_user.id
    user_info = stats.get_user_info(user_id)
    if not user_info:
        await message.reply("У вас пока нет статистики.")
        return
    
    text = f"""
📊 <b>Ваша статистика</b>

👤 Имя: {user_info.get('first_name', 'Неизвестно')}
🆔 ID: <code>{user_id}</code>

💰 Баланс: {user_info.get('balance', 0)} монет
🎮 Всего игр: {user_info.get('games_played', 0)}
🏆 Побед: {user_info.get('wins', 0)}
💔 Поражений: {user_info.get('losses', 0)}

📈 Crash игр: {user_info.get('crash_games', 0)}
   Побед: {user_info.get('crash_wins', 0)}
   Поражений: {user_info.get('crash_losses', 0)}

🎲 Chips игр: {user_info.get('chips_games', 0)}
   Побед: {user_info.get('chips_wins', 0)}
   Поражений: {user_info.get('chips_losses', 0)}

💎 Лучший множитель: {user_info.get('biggest_multiplier', 1.0)}x
💰 Всего ставок: {user_info.get('total_bet', 0)}
💵 Всего выигрышей: {user_info.get('total_win', 0)}
    """
    await message.reply(text, parse_mode=ParseMode.HTML)

@dp.message_handler(commands=['top'])
async def top_command(message: types.Message):
    text = top_system.get_top_text("balance")
    await message.reply(text, parse_mode=ParseMode.HTML)

@dp.message_handler(commands=['top_wins'])
async def top_wins_command(message: types.Message):
    text = top_system.get_top_text("wins")
    await message.reply(text, parse_mode=ParseMode.HTML)

@dp.message_handler(commands=['top_multiplier'])
async def top_multiplier_command(message: types.Message):
    text = top_system.get_top_text("multiplier")
    await message.reply(text, parse_mode=ParseMode.HTML)

@dp.message_handler(commands=['top_crash'])
async def top_crash_command(message: types.Message):
    text = top_system.get_top_text("crash_wins")
    await message.reply(text, parse_mode=ParseMode.HTML)

@dp.message_handler(commands=['top_chips'])
async def top_chips_command(message: types.Message):
    text = top_system.get_top_text("chips_wins")
    await message.reply(text, parse_mode=ParseMode.HTML)

# Регистрация полезных команд
@dp.message_handler(commands=['help'])
async def help_command(message: types.Message):
    await UsefulCommands.cmd_help(message, stats, top_system)

@dp.message_handler(commands=['balance'])
async def balance_command(message: types.Message):
    await UsefulCommands.cmd_balance(message, stats)

@dp.message_handler(commands=['rules'])
async def rules_command(message: types.Message):
    await UsefulCommands.cmd_rules(message, stats)

@dp.message_handler(commands=['faq'])
async def faq_command(message: types.Message):
    await UsefulCommands.cmd_faq(message, stats)

@dp.message_handler(commands=['support'])
async def support_command(message: types.Message):
    await UsefulCommands.cmd_support(message, stats)

@dp.message_handler(commands=['daily'])
async def daily_command(message: types.Message):
    await UsefulCommands.cmd_daily(message, stats, db)

@dp.message_handler(commands=['referral'])
async def referral_command(message: types.Message):
    await UsefulCommands.cmd_referral(message, stats, db)

@dp.message_handler(commands=['about'])
async def about_command(message: types.Message):
    await UsefulCommands.cmd_about(message)

@dp.message_handler(commands=['feedback'])
async def feedback_command(message: types.Message):
    await UsefulCommands.cmd_feedback(message, stats)

# Обработчик колбэков для полезных команд
@dp.callback_query_handler(lambda c: c.data in ['menu_games', 'menu_stats', 'menu_balance', 
                                                'menu_daily', 'menu_rules', 'menu_faq', 
                                                'back_to_help', 'copy_ref_link'])
async def useful_callbacks(call: types.CallbackQuery):
    await process_useful_callbacks(call, stats, top_system, db)

# ================ ЗАПУСК БОТА ================
async def on_startup(dp):
    # Запускаем автообновление топа
    asyncio.create_task(top_system.auto_update(stats))
    logging.info("Бот запущен!")

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True, on_startup=on_startup)