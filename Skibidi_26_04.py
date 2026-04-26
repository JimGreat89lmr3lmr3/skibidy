import hashlib
import json
import time
import threading
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import queue
from decimal import Decimal, getcontext
import math
import random

# Установка высокой точности для Decimal
getcontext().prec = 28

# Константы автоматической симуляции
TRANSACTION_INTERVAL = 2.0      # секунд между транзакциями
MINING_DELAY = 1.0              # задержка перед майнингом после достижения 10 транзакций
MEMPOOL_LIMIT = 10              # порог для запуска майнинга


# ========== КЛАСС ТУЛТИП (ПОДСКАЗКИ) ==========
class ToolTip:
    """Класс для создания всплывающих подсказок"""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip_window = None
        widget.bind('<Enter>', self.show_tip)
        widget.bind('<Leave>', self.hide_tip)

    def show_tip(self, event=None):
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify=tk.LEFT,
                         background="#ffffe0", relief=tk.SOLID, borderwidth=1,
                         font=("Arial", 10, "normal"))
        label.pack()

    def hide_tip(self, event=None):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None


# ========== КЛАСС ТРАНЗАКЦИИ ==========
class Transaction:
    """Класс для представления транзакции в блокчейне"""

    def __init__(self, sender: str, receiver: str, amount: Decimal, timestamp: float = None):
        self.sender = sender
        self.receiver = receiver
        self.amount = amount
        self.timestamp = timestamp or time.time()
        self.txid = self.calculate_hash()

    def calculate_hash(self) -> str:
        """Вычисляет хэш транзакции (показывается в логах)"""
        tx_string = f"{self.sender}{self.receiver}{self.amount}{self.timestamp}"
        hash_input = f"Входные данные: sender={self.sender}, receiver={self.receiver}, amount={self.amount}, timestamp={self.timestamp}"
        result = hashlib.sha256(tx_string.encode()).hexdigest()

        # Сохраняем информацию для отображения
        self.calculation_steps = [
            hash_input,
            f"Строка для хэширования: '{tx_string}'",
            f"Результат SHA-256: {result}"
        ]

        return result

    def to_dict(self) -> dict:
        """Конвертирует транзакцию в словарь"""
        return {
            'txid': self.txid,
            'sender': self.sender,
            'receiver': self.receiver,
            'amount': float(self.amount),
            'timestamp': self.timestamp,
            'time_str': datetime.fromtimestamp(self.timestamp).strftime('%Y-%m-%d %H:%M:%S'),
            'calculation_steps': self.calculation_steps if hasattr(self, 'calculation_steps') else []
        }

    def get_calculation_details(self) -> List[str]:
        """Возвращает подробные шаги вычисления"""
        if hasattr(self, 'calculation_steps'):
            return self.calculation_steps
        return ["Детали вычисления недоступны"]

    def __str__(self) -> str:
        return f"Tx({self.txid[:8]}...: {self.sender} -> {self.receiver}: {self.amount})"


# ========== КЛАСС БЛОКА ==========
class Block:
    """Класс для представления блока в блокчейне"""

    def __init__(self, index: int, transactions: List[Transaction],
                 previous_hash: str, timestamp: float = None):
        self.index = index
        self.transactions = transactions
        self.timestamp = timestamp or time.time()
        self.previous_hash = previous_hash
        self.nonce = 0
        self.hash = self.calculate_hash()
        self.calculation_steps = []

    def calculate_hash(self, show_steps: bool = False) -> str:
        """Вычисляет хэш блока"""
        transactions_data = json.dumps([tx.to_dict() for tx in self.transactions], sort_keys=True)
        block_string = (f"{self.index}{self.previous_hash}"
                        f"{self.timestamp}{transactions_data}"
                        f"{self.nonce}")

        if show_steps:
            self.calculation_steps = [
                f"=== ВЫЧИСЛЕНИЕ ХЭША БЛОКА #{self.index} ===",
                f"Данные блока:",
                f"  Индекс: {self.index}",
                f"  Предыдущий хэш: {self.previous_hash}",
                f"  Временная метка: {self.timestamp}",
                f"  Количество транзакций: {len(self.transactions)}",
                f"  Nonce: {self.nonce}",
                f"Строка для хэширования: '{block_string[:100]}...'",
                f"Длина строки: {len(block_string)} символов"
            ]

        result = hashlib.sha256(block_string.encode()).hexdigest()

        if show_steps:
            self.calculation_steps.extend([
                f"Алгоритм: SHA-256",
                f"Результат хэширования: {result}",
                f"Длина хэша: {len(result)} символов (64 hex-символа)"
            ])

        return result

    def mine_block(self, difficulty: int = 0) -> List[str]:
        """Майнинг блока (без сложности или с указанной)"""
        mining_steps = []

        if difficulty > 0:
            target = '0' * difficulty
            mining_steps.append(f"=== НАЧАЛО МАЙНИНГА БЛОКА #{self.index} ===")
            mining_steps.append(f"Целевой паттерн: {target} (первые {difficulty} символов - нули)")
            mining_steps.append(f"Начальный nonce: {self.nonce}")

            attempt = 0
            start_time = time.time()

            while self.hash[:difficulty] != target:
                self.nonce += 1
                attempt += 1
                self.hash = self.calculate_hash()

                # Показываем прогресс каждые 1000 попыток
                if attempt % 1000 == 0:
                    mining_steps.append(f"Попытка {attempt}: nonce={self.nonce}, hash={self.hash[:16]}...")

                # Защита от бесконечного цикла
                if attempt > 1000000:  # Максимум 1 миллион попыток
                    mining_steps.append(f"Достигнут предел попыток (1,000,000)")
                    break

            mining_time = time.time() - start_time
            mining_steps.append(f"=== МАЙНИНГ ЗАВЕРШЕН ===")
            mining_steps.append(f"Итоговый nonce: {self.nonce}")
            mining_steps.append(f"Итоговый хэш: {self.hash}")
            mining_steps.append(f"Попыток: {attempt}")
            mining_steps.append(f"Время: {mining_time:.2f} секунд")
            mining_steps.append(f"Хэш начинается с: {self.hash[:difficulty]} (соответствует цели {target})")
        else:
            # Без сложности - просто вычисляем хэш
            mining_steps.append(f"=== СОЗДАНИЕ БЛОКА #{self.index} (без майнинга) ===")
            mining_steps.append(f"Nonce установлен в: {self.nonce}")
            self.hash = self.calculate_hash(show_steps=True)
            mining_steps.extend(self.calculation_steps)
            mining_steps.append(f"Блок создан мгновенно (без доказательства работы)")

        return mining_steps

    def is_valid(self) -> bool:
        """Проверяет валидность блока"""
        return self.hash == self.calculate_hash()

    def to_dict(self) -> dict:
        """Конвертирует блок в словарь"""
        return {
            'index': self.index,
            'timestamp': self.timestamp,
            'time_str': datetime.fromtimestamp(self.timestamp).strftime('%Y-%m-%d %H:%M:%S'),
            'transactions': [tx.to_dict() for tx in self.transactions],
            'previous_hash': self.previous_hash,
            'hash': self.hash,
            'nonce': self.nonce,
            'calculation_steps': self.calculation_steps
        }

    def __str__(self) -> str:
        return f"Block #{self.index} [Hash: {self.hash[:8]}..., Prev: {self.previous_hash[:8]}...]"


# ========== КЛАСС БЛОКЧЕЙН-СЕТИ ==========
class BlockchainNetwork:
    """Класс для представления отдельной блокчейн-сети"""

    def __init__(self, name: str, use_mining: bool = False, difficulty: int = 0):
        self.name = name
        self.use_mining = use_mining  # Использовать ли майнинг
        self.difficulty = difficulty if use_mining else 0
        self.chain: List[Block] = []
        self.pending_transactions: List[Transaction] = []
        self.mining_reward = Decimal('10.0')
        self.miners = {}
        self.logs = []
        self.calculation_logs = []  # Отдельный лог для вычислений
        self.lock = threading.Lock()  # Для синхронизации доступа к pending_transactions

        # Начальные балансы для всех участников
        self.initial_balances = {
            'Alice': Decimal('100.0'),
            'Bob': Decimal('100.0'),
            'Charlie': Decimal('100.0'),
            'David': Decimal('100.0'),
            'Eve': Decimal('100.0'),
            'Miner01': Decimal('50.0'),
            'Miner02': Decimal('50.0'),
            'System': Decimal('1000000.0')  # Системный аккаунт для наград
        }

        # Список всех участников (для визуализации)
        self.participants = list(self.initial_balances.keys())

        # Создаем генезис-блок с начальным распределением
        self.create_genesis_block()

        mode = "с майнингом" if use_mining else "без майнинга"
        diff_info = f", сложность: {difficulty}" if use_mining else ""
        self._log(f"Сеть '{name}' инициализирована в режиме {mode}{diff_info}")
        self._log(f"Начальные балансы установлены для всех участников")

    def _log(self, message: str) -> None:
        """Добавляет запись в лог"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = f"[{timestamp}] {message}"
        self.logs.append(log_entry)

    def _log_calculation(self, message: str) -> None:
        """Добавляет запись в лог вычислений"""
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
        log_entry = f"[{timestamp}] {message}"
        self.calculation_logs.append(log_entry)

    def create_genesis_block(self) -> None:
        """Создает генезис-блок с начальным распределением средств"""
        genesis_transactions = []

        # Создаем транзакции для начального распределения средств
        for user, balance in self.initial_balances.items():
            if user != "System":  # System - источник средств
                tx = Transaction("System", user, balance)
                genesis_transactions.append(tx)
                self._log_calculation(f"Создание начальной транзакции: System -> {user}: {balance}")

        genesis_block = Block(0, genesis_transactions, "0" * 64)  # 64 нуля для genesis

        if self.use_mining:
            mining_steps = genesis_block.mine_block(self.difficulty)
            for step in mining_steps:
                self._log_calculation(step)
        else:
            genesis_block.hash = genesis_block.calculate_hash(show_steps=True)
            for step in genesis_block.calculation_steps:
                self._log_calculation(step)

        self.chain.append(genesis_block)
        self._log("Создан генезис-блок с начальным распределением средств")

        # Показываем начальные балансы
        for user, balance in self.initial_balances.items():
            if user != "System":
                self._log(f"Начальный баланс {user}: {balance}")

    def get_latest_block(self) -> Block:
        """Возвращает последний блок в цепи"""
        return self.chain[-1]

    def get_available_balance(self, address: str) -> Decimal:
        """
        Возвращает доступный баланс с учётом исходящих неподтверждённых транзакций.
        """
        total = self.get_balance(address)
        # Вычитаем сумму всех неподтверждённых исходящих транзакций
        with self.lock:
            for tx in self.pending_transactions:
                if tx.sender == address:
                    total -= tx.amount
        return total

    def add_transaction(self, sender: str, receiver: str, amount: Decimal) -> bool:
        """Добавляет новую транзакцию в список ожидания"""
        self._log_calculation(f"=== ПРОВЕРКА ТРАНЗАКЦИИ ===")
        self._log_calculation(f"Отправитель: {sender}")
        self._log_calculation(f"Получатель: {receiver}")
        self._log_calculation(f"Сумма: {amount}")

        if amount <= Decimal('0'):
            self._log_calculation(f"ОШИБКА: сумма должна быть положительной")
            self._log(f"Ошибка: некорректная сумма транзакции: {amount}")
            return False

        # Проверка баланса с учётом неподтверждённых
        available = self.get_available_balance(sender)
        self._log_calculation(f"Доступный баланс отправителя {sender}: {available}")

        if sender != "System" and available < amount:
            self._log_calculation(f"ОШИБКА: недостаточно средств (доступно {available} < {amount})")
            self._log(f"Ошибка: недостаточно средств у отправителя {sender}")
            return False

        self._log_calculation(f"Баланс достаточен, создаем транзакцию...")
        transaction = Transaction(sender, receiver, amount)

        # Логируем вычисление хэша транзакции
        for step in transaction.get_calculation_details():
            self._log_calculation(step)

        with self.lock:
            self.pending_transactions.append(transaction)
        self._log_calculation(f"Транзакция добавлена в очередь. ID: {transaction.txid}")
        self._log(f"Добавлена транзакция: {sender} -> {receiver}: {amount}")
        return True

    def mine_pending_transactions(self, miner_address: str) -> tuple[bool, List[str]]:
        """Майнит блок с ожидающими транзакциями"""
        with self.lock:
            if not self.pending_transactions:
                self._log("Нет транзакций для майнинга")
                return False, ["Нет транзакций для майнинга"]

            self._log(f"Начало майнинга блока #{len(self.chain)} (транзакций: {len(self.pending_transactions)})")
            mining_steps = [f"=== НАЧАЛО МАЙНИНГА БЛОКА #{len(self.chain)} ==="]

            # Добавляем транзакцию с наградой майнеру
            if self.use_mining:
                reward_tx = Transaction("System", miner_address, self.mining_reward)
                self._log_calculation(f"Создание награды майнеру: System -> {miner_address}: {self.mining_reward}")
                for step in reward_tx.get_calculation_details():
                    self._log_calculation(step)
                self.pending_transactions.append(reward_tx)
                mining_steps.append(f"Добавлена награда майнеру: {self.mining_reward}")
            else:
                mining_steps.append(f"Режим без майнинга: награда не добавляется")

            # Копируем список транзакций для блока
            transactions_for_block = self.pending_transactions.copy()
            # Очищаем мемпул (после создания блока)
            self.pending_transactions.clear()

        # Создаем и майним новый блок (вне блокировки, так как это долго)
        block = Block(
            index=len(self.chain),
            transactions=transactions_for_block,
            previous_hash=self.get_latest_block().hash
        )

        mining_steps.append(f"Создан блок #{block.index}")
        mining_steps.append(f"Предыдущий хэш: {self.get_latest_block().hash[:16]}...")
        mining_steps.append(f"Количество транзакций в блоке: {len(block.transactions)}")

        # Майнинг или простое создание блока
        if self.use_mining:
            block_mining_steps = block.mine_block(self.difficulty)
            mining_steps.extend(block_mining_steps)
            for step in block_mining_steps:
                self._log_calculation(step)
        else:
            block.hash = block.calculate_hash(show_steps=True)
            mining_steps.extend(block.calculation_steps)
            for step in block.calculation_steps:
                self._log_calculation(step)

        self.chain.append(block)

        # Обновляем статистику майнеров
        if miner_address not in self.miners:
            self.miners[miner_address] = {'blocks_mined': 0, 'total_reward': Decimal('0')}
        self.miners[miner_address]['blocks_mined'] += 1
        if self.use_mining:
            self.miners[miner_address]['total_reward'] += self.mining_reward

        mining_steps.append(f"Блок #{block.index} успешно добавлен в цепь")
        mining_steps.append(f"Текущая длина цепи: {len(self.chain)} блоков")

        self._log(f"Блок #{block.index} успешно создан. Хэш: {block.hash[:8]}...")
        return True, mining_steps

    def is_chain_valid(self) -> tuple[bool, str, List[str]]:
        """Проверяет целостность всей цепи блоков"""
        validation_steps = ["=== ПРОВЕРКА ЦЕЛОСТНОСТИ ЦЕПИ ==="]

        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]

            validation_steps.append(f"\nПроверка блока #{current_block.index}:")

            # Проверяем хэш текущего блока
            calculated_hash = current_block.calculate_hash(show_steps=True)
            if current_block.hash != calculated_hash:
                validation_steps.append(f"  ✗ Неверный хэш блока!")
                validation_steps.append(f"    Ожидаемый: {current_block.hash}")
                validation_steps.append(f"    Полученный: {calculated_hash}")
                return False, f"Неверный хэш блока #{current_block.index}", validation_steps
            validation_steps.append(f"  ✓ Хэш блока валиден")

            # Проверяем связь с предыдущим блоком
            if current_block.previous_hash != previous_block.hash:
                validation_steps.append(f"  ✗ Неверная ссылка на предыдущий блок!")
                validation_steps.append(f"    Ожидаемый предыдущий хэш: {previous_block.hash}")
                validation_steps.append(f"    Фактический предыдущий хэш: {current_block.previous_hash}")
                return False, f"Неверная ссылка на предыдущий блок в блоке #{current_block.index}", validation_steps
            validation_steps.append(f"  ✓ Связь с предыдущим блоком валидна")

        validation_steps.append(f"\n✓ Все блоки цепи валидны!")
        validation_steps.append(f"✓ Все связи между блоками корректны!")
        validation_steps.append(f"✓ Цепь из {len(self.chain)} блоков прошла проверку")

        return True, "Цепочка валидна", validation_steps

    def get_balance(self, address: str) -> Decimal:
        """Вычисляет баланс адреса"""
        balance = Decimal('0.0')

        for block in self.chain:
            for transaction in block.transactions:
                if transaction.sender == address:
                    balance -= transaction.amount
                if transaction.receiver == address:
                    balance += transaction.amount

        # Добавляем начальный баланс если это начальный пользователь
        if address in self.initial_balances and address != "System":
            balance += self.initial_balances[address]

        return balance

    def get_chain_info(self) -> dict:
        """Возвращает информацию о цепи"""
        is_valid, message, _ = self.is_chain_valid()
        return {
            'name': self.name,
            'length': len(self.chain),
            'use_mining': self.use_mining,
            'difficulty': self.difficulty,
            'pending_transactions': len(self.pending_transactions),
            'valid': is_valid,
            'mining_reward': float(self.mining_reward) if self.use_mining else 0,
            'total_miners': len(self.miners),
            'mode': 'С майнингом' if self.use_mining else 'Без майнинга'
        }

    def get_calculation_logs(self, limit: int = 50) -> List[str]:
        """Возвращает последние записи лога вычислений"""
        return self.calculation_logs[-limit:] if limit > 0 else self.calculation_logs


# ========== МЕНЕДЖЕР МУЛЬТИСЕТЕВОГО БЛОКЧЕЙНА ==========
class MultiNetworkBlockchainManager:
    """Менеджер для управления несколькими блокчейн-сетями"""

    def __init__(self):
        self.networks: Dict[str, BlockchainNetwork] = {}
        self.global_log = []
        self.global_calculation_log = []
        self.active_network = None

        self._log("Менеджер мультисетевого блокчейна инициализирован")

    def _log(self, message: str) -> None:
        """Добавляет запись в глобальный лог"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = f"[{timestamp}] {message}"
        self.global_log.append(log_entry)

    def _log_calculation(self, message: str) -> None:
        """Добавляет запись в глобальный лог вычислений"""
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
        log_entry = f"[{timestamp}] {message}"
        self.global_calculation_log.append(log_entry)

    def create_network(self, name: str, use_mining: bool = False, difficulty: int = 2) -> bool:
        """Создает новую блокчейн-сеть"""
        if name in self.networks:
            self._log(f"Ошибка: сеть с именем '{name}' уже существует")
            return False

        network = BlockchainNetwork(name, use_mining, difficulty)
        self.networks[name] = network

        if not self.active_network:
            self.active_network = name

        mode = "с майнингом" if use_mining else "без майнинга"
        self._log(f"Создана новая сеть: '{name}' (режим: {mode}, сложность: {difficulty})")
        return True

    def switch_network(self, name: str) -> bool:
        """Переключает активную сеть"""
        if name not in self.networks:
            self._log(f"Ошибка: сеть '{name}' не найдена")
            return False

        self.active_network = name
        self._log(f"Активная сеть изменена на '{name}'")
        return True

    def get_network(self, name: str = None) -> Optional[BlockchainNetwork]:
        """Возвращает сеть по имени или активную сеть"""
        network_name = name or self.active_network
        return self.networks.get(network_name)

    def validate_all_networks(self) -> List[tuple]:
        """Проверяет целостность всех сетей"""
        results = []
        for name, network in self.networks.items():
            is_valid, message, steps = network.is_chain_valid()
            results.append((name, is_valid, message, steps))
            self._log(f"Проверка сети '{name}': {message}")
            for step in steps:
                self._log_calculation(step)
        return results

    def get_network_stats(self) -> Dict:
        """Возвращает статистику по всем сетям"""
        stats = {}
        for name, network in self.networks.items():
            stats[name] = network.get_chain_info()
        return stats


# ========== ГРАФИЧЕСКИЙ ИНТЕРФЕЙС ==========
class BlockchainGUI:
    """Графический интерфейс для мультисетевого блокчейна"""

    def __init__(self, root):
        self.root = root
        self.root.title("Мультисетевой Блокчейн Симулятор с Автоматической Симуляцией")
        self.root.geometry("1400x800")

        # Инициализация менеджера блокчейна
        self.manager = MultiNetworkBlockchainManager()

        # Очередь для обновления интерфейса из потоков
        self.update_queue = queue.Queue()

        # Флаг для показа вычислений
        self.show_calculations = tk.BooleanVar(value=True)

        # Словарь для соответствия отображаемых имен реальным именам сетей
        self.network_display_map = {}

        # Данные для визуализации
        self.node_positions = {}  # координаты узлов (участников)
        self.participants = ["Alice", "Bob", "Charlie", "David", "Eve", "Miner01", "Miner02", "System"]
        self.node_colors = {p: self._get_color(p) for p in self.participants}
        self.transaction_animation = []  # для анимации транзакций (список (от, к, время))

        # Параметры автоматической симуляции
        self.simulation_running = False
        self.simulation_thread = None
        self.mining_lock = threading.Lock()          # блокировка для предотвращения одновременного майнинга
        self.mining_scheduled = False                # флаг, что уже запланирован майнинг
        self.schedule_lock = threading.Lock()        # блокировка для доступа к mining_scheduled

        # Настройка стилей
        self.setup_styles()

        # Создание интерфейса
        self.create_widgets()

        # Запуск обработки обновлений
        self.process_updates()

        # Создаем тестовые сети
        self.manager.create_network("Быстрая сеть", use_mining=False)
        self.manager.create_network("Сеть с майнингом", use_mining=True, difficulty=2)
        self.update_network_list()
        self.show_network_info()

        # Показываем начальные балансы
        self.log_message("=== НАЧАЛЬНЫЕ БАЛАНСЫ ===")
        self.log_message("Все участники получили начальные средства")

        # Запускаем обновление визуализации
        self.update_visualization()

    def _get_color(self, participant):
        """Возвращает цвет для участника"""
        colors = {
            'Alice': '#ff9999',
            'Bob': '#99ff99',
            'Charlie': '#9999ff',
            'David': '#ffff99',
            'Eve': '#ff99ff',
            'Miner01': '#ffcc99',
            'Miner02': '#99ccff',
            'System': '#c0c0c0'
        }
        return colors.get(participant, '#cccccc')

    def setup_styles(self):
        """Настраивает стили интерфейса"""
        style = ttk.Style()
        style.theme_use('clam')

        # Цветовая схема
        self.colors = {
            'bg': '#1a1a2e',
            'fg': '#e6e6e6',
            'widget_bg': '#16213e',
            'button_bg': '#0f4c75',
            'button_fg': '#ffffff',
            'success': '#4CAF50',
            'warning': '#FF9800',
            'error': '#F44336',
            'block_bg': '#0f3460',
            'log_bg': '#0d1117',
            'calculation_bg': '#1c1c1c',
            'calculation_fg': '#00ff00',
            'frame_bg': '#1e1e2e'
        }

        # Настройка цветов
        self.root.configure(bg=self.colors['bg'])

        style.configure('TFrame', background=self.colors['bg'])
        style.configure('TLabel', background=self.colors['bg'], foreground=self.colors['fg'])
        style.configure('TButton', background=self.colors['button_bg'], foreground=self.colors['button_fg'])
        style.configure('TLabelframe', background=self.colors['bg'], foreground=self.colors['fg'])
        style.configure('TLabelframe.Label', background=self.colors['bg'], foreground=self.colors['fg'])
        style.configure('TCheckbutton', background=self.colors['bg'], foreground=self.colors['fg'])

    def create_widgets(self):
        """Создает интерфейс с вкладками"""
        # Основной контейнер с вкладками
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # ===== ВКЛАДКА 1: ОСНОВНЫЕ ОПЕРАЦИИ =====
        operations_frame = ttk.Frame(notebook)
        notebook.add(operations_frame, text="Основные операции")

        # Левая панель - Сети
        left_panel = ttk.Frame(operations_frame)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Создание сети
        network_frame = ttk.LabelFrame(left_panel, text="Создание сети", padding=10)
        network_frame.pack(fill=tk.X, pady=5)

        ttk.Label(network_frame, text="Имя сети:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.network_name_var = tk.StringVar(value="Сеть1")
        ttk.Entry(network_frame, textvariable=self.network_name_var, width=20).grid(row=0, column=1, pady=2, padx=5)

        self.use_mining_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(network_frame, text="Майнинг", variable=self.use_mining_var).grid(row=1, column=0, sticky=tk.W,
                                                                                          pady=2)

        ttk.Label(network_frame, text="Сложность:").grid(row=1, column=1, sticky=tk.W, pady=2, padx=5)
        self.difficulty_var = tk.IntVar(value=2)
        ttk.Spinbox(network_frame, from_=1, to=5, textvariable=self.difficulty_var, width=5).grid(row=1, column=2,
                                                                                                  pady=2, padx=5)

        ttk.Button(network_frame, text="Создать сеть", command=self.create_network).grid(row=2, column=0, columnspan=3,
                                                                                         pady=10)
        ToolTip(self.root.nametowidget(network_frame.winfo_children()[-1]), "Создать новую блокчейн-сеть. Если майнинг включен, блоки требуют вычислительной работы.")

        # Список сетей
        list_frame = ttk.LabelFrame(left_panel, text="Сети", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.network_listbox = tk.Listbox(list_frame, height=8, bg=self.colors['widget_bg'],
                                          fg=self.colors['fg'], selectbackground=self.colors['button_bg'])
        self.network_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.network_listbox.bind('<<ListboxSelect>>', self.on_network_select)

        list_buttons = ttk.Frame(list_frame)
        list_buttons.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))

        ttk.Button(list_buttons, text="Переключить", command=self.switch_network, width=12).pack(pady=2)
        ttk.Button(list_buttons, text="Удалить", command=self.delete_network, width=12).pack(pady=2)

        # Правая панель - Транзакции и майнинг
        right_panel = ttk.Frame(operations_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Транзакции
        tx_frame = ttk.LabelFrame(right_panel, text="Транзакции", padding=10)
        tx_frame.pack(fill=tk.X, pady=5)

        # Отправитель и получатель
        tx_row1 = ttk.Frame(tx_frame)
        tx_row1.pack(fill=tk.X, pady=5)

        ttk.Label(tx_row1, text="От:").pack(side=tk.LEFT)
        self.sender_var = tk.StringVar(value="Alice")
        ttk.Combobox(tx_row1, textvariable=self.sender_var,
                     values=["Alice", "Bob", "Charlie", "David", "Eve", "Miner01", "Miner02"],
                     width=12, state="readonly").pack(side=tk.LEFT, padx=5)

        ttk.Label(tx_row1, text="→ Кому:").pack(side=tk.LEFT, padx=(10, 0))
        self.receiver_var = tk.StringVar(value="Bob")
        ttk.Combobox(tx_row1, textvariable=self.receiver_var,
                     values=["Alice", "Bob", "Charlie", "David", "Eve", "Miner01", "Miner02"],
                     width=12, state="readonly").pack(side=tk.LEFT, padx=5)

        # Сумма
        tx_row2 = ttk.Frame(tx_frame)
        tx_row2.pack(fill=tk.X, pady=5)

        ttk.Label(tx_row2, text="Сумма:").pack(side=tk.LEFT)
        self.amount_var = tk.DoubleVar(value=5.0)
        ttk.Spinbox(tx_row2, from_=0.1, to=1000.0,
                    increment=0.1, textvariable=self.amount_var, width=12).pack(side=tk.LEFT, padx=5)

        ttk.Button(tx_frame, text="Создать транзакцию",
                   command=self.create_transaction).pack(fill=tk.X, pady=(5, 0))
        ToolTip(self.root.nametowidget(tx_frame.winfo_children()[-1]), "Создать транзакцию и добавить в пул ожидания. Баланс изменится только после включения в блок.")

        # Быстрые транзакции
        quick_frame = ttk.Frame(tx_frame)
        quick_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(quick_frame, text="A→B:10",
                   command=lambda: self.create_quick_transaction("Alice", "Bob", 10)).pack(side=tk.LEFT, fill=tk.X,
                                                                                           expand=True, padx=1)
        ttk.Button(quick_frame, text="B→C:5",
                   command=lambda: self.create_quick_transaction("Bob", "Charlie", 5)).pack(side=tk.LEFT, fill=tk.X,
                                                                                            expand=True, padx=1)
        ttk.Button(quick_frame, text="C→D:3",
                   command=lambda: self.create_quick_transaction("Charlie", "David", 3)).pack(side=tk.LEFT, fill=tk.X,
                                                                                              expand=True, padx=1)

        # ===== ПАНЕЛЬ МАЙНИНГА =====
        mining_frame = ttk.LabelFrame(right_panel, text="Создание блока", padding=10)
        mining_frame.pack(fill=tk.X, pady=5)

        ttk.Label(mining_frame, text="Майнер:").pack(anchor=tk.W)
        self.miner_var = tk.StringVar(value="Miner01")
        ttk.Combobox(mining_frame, textvariable=self.miner_var,
                     values=["Miner01", "Miner02", "Alice", "Bob", "Charlie"],
                     width=20, state="readonly").pack(fill=tk.X, pady=5)

        ttk.Button(mining_frame, text="СОЗДАТЬ БЛОК",
                   command=self.start_mining,
                   style="Accent.TButton").pack(fill=tk.X, pady=10)
        ToolTip(self.root.nametowidget(mining_frame.winfo_children()[-1]), "Создать новый блок из ожидающих транзакций. Если сеть с майнингом, потребуется время.")

        self.mining_status = ttk.Label(mining_frame, text="Готов к созданию блока",
                                       foreground=self.colors['success'])
        self.mining_status.pack()

        # ===== ПАНЕЛЬ АВТОМАТИЧЕСКОЙ СИМУЛЯЦИИ =====
        auto_frame = ttk.LabelFrame(right_panel, text="Автоматическая симуляция", padding=10)
        auto_frame.pack(fill=tk.X, pady=5)

        btn_frame = ttk.Frame(auto_frame)
        btn_frame.pack(fill=tk.X, pady=5)

        self.sim_start_btn = ttk.Button(btn_frame, text="▶ Старт", command=self.start_simulation, width=10)
        self.sim_start_btn.pack(side=tk.LEFT, padx=2)

        self.sim_stop_btn = ttk.Button(btn_frame, text="■ Стоп", command=self.stop_simulation, width=10, state=tk.DISABLED)
        self.sim_stop_btn.pack(side=tk.LEFT, padx=2)

        # Информация о фиксированных параметрах
        ttk.Label(auto_frame, text=f"Транзакции каждые {TRANSACTION_INTERVAL:.1f} сек, майнинг при {MEMPOOL_LIMIT} tx через {MINING_DELAY:.1f} сек").pack(pady=5)

        self.sim_status = ttk.Label(auto_frame, text="Симуляция остановлена", foreground=self.colors['warning'])
        self.sim_status.pack(pady=5)

        # Информация о сети
        info_frame = ttk.LabelFrame(right_panel, text="Информация о сети", padding=10)
        info_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.network_info_text = tk.Text(info_frame, height=10,
                                         bg=self.colors['block_bg'],
                                         fg=self.colors['fg'],
                                         font=('Consolas', 9),
                                         wrap=tk.WORD)
        self.network_info_text.pack(fill=tk.BOTH, expand=True)

        # ===== ВКЛАДКА 2: ВИЗУАЛИЗАЦИЯ СЕТИ =====
        viz_frame = ttk.Frame(notebook)
        notebook.add(viz_frame, text="Визуализация сети")

        self.canvas = tk.Canvas(viz_frame, bg='white', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Пояснение к визуализации
        legend_frame = ttk.Frame(viz_frame)
        legend_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(legend_frame, text="Узлы (участники):").pack(side=tk.LEFT, padx=5)
        for p, color in self.node_colors.items():
            if p != "System":
                frm = ttk.Frame(legend_frame)
                frm.pack(side=tk.LEFT, padx=5)
                lbl = tk.Label(frm, bg=color, width=2, height=1)
                lbl.pack(side=tk.LEFT)
                ttk.Label(frm, text=p).pack(side=tk.LEFT, padx=2)

        ttk.Label(legend_frame, text="  → активная транзакция (в мемпуле)").pack(side=tk.LEFT, padx=10)

        # ===== ВКЛАДКА 3: ЛОГИ И ВЫЧИСЛЕНИЯ =====
        logs_frame = ttk.Frame(notebook)
        notebook.add(logs_frame, text="Логи")

        log_notebook = ttk.Notebook(logs_frame)
        log_notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Логи событий
        event_log_frame = ttk.Frame(log_notebook)
        log_notebook.add(event_log_frame, text="События")

        self.log_text = scrolledtext.ScrolledText(event_log_frame,
                                                  bg=self.colors['log_bg'],
                                                  fg=self.colors['fg'],
                                                  font=('Consolas', 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # Детальные вычисления
        calc_frame = ttk.Frame(log_notebook)
        log_notebook.add(calc_frame, text="Вычисления")

        self.calc_text = scrolledtext.ScrolledText(calc_frame,
                                                   bg=self.colors['calculation_bg'],
                                                   fg=self.colors['calculation_fg'],
                                                   font=('Courier New', 9))
        self.calc_text.pack(fill=tk.BOTH, expand=True)

        # ===== ВКЛАДКА 4: БЛОКИ И СТАТИСТИКА =====
        data_frame = ttk.Frame(notebook)
        notebook.add(data_frame, text="Данные")

        data_notebook = ttk.Notebook(data_frame)
        data_notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Блоки
        blocks_frame = ttk.Frame(data_notebook)
        data_notebook.add(blocks_frame, text="Блоки")

        self.blocks_text = scrolledtext.ScrolledText(blocks_frame,
                                                     bg=self.colors['block_bg'],
                                                     fg=self.colors['fg'],
                                                     font=('Consolas', 9))
        self.blocks_text.pack(fill=tk.BOTH, expand=True)

        # Статистика
        stats_frame = ttk.Frame(data_notebook)
        data_notebook.add(stats_frame, text="Статистика")

        self.stats_text = scrolledtext.ScrolledText(stats_frame,
                                                    bg=self.colors['widget_bg'],
                                                    fg=self.colors['fg'],
                                                    font=('Consolas', 9))
        self.stats_text.pack(fill=tk.BOTH, expand=True)

        # Статусная строка
        self.status_var = tk.StringVar(value="Готов к работе. Совет: создайте транзакцию, затем создайте блок для её подтверждения.")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN,
                               background=self.colors['button_bg'], foreground='white')
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # Стиль для акцентной кнопки
        style = ttk.Style()
        style.configure("Accent.TButton",
                        background="#007acc",
                        foreground="white",
                        font=('Arial', 10, 'bold'),
                        padding=10)

    # ========== МЕТОДЫ АВТОМАТИЧЕСКОЙ СИМУЛЯЦИИ ==========
    def start_simulation(self):
        """Запускает автоматическую симуляцию в фоновом потоке"""
        if self.simulation_running:
            return
        self.simulation_running = True
        self.sim_start_btn.config(state=tk.DISABLED)
        self.sim_stop_btn.config(state=tk.NORMAL)
        self.sim_status.config(text="Симуляция запущена", foreground=self.colors['success'])
        self.simulation_thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self.simulation_thread.start()
        self.log_message("Автоматическая симуляция запущена (транзакции каждые {:.1f} сек)".format(TRANSACTION_INTERVAL))

    def stop_simulation(self):
        """Останавливает автоматическую симуляцию"""
        self.simulation_running = False
        self.sim_start_btn.config(state=tk.NORMAL)
        self.sim_stop_btn.config(state=tk.DISABLED)
        self.sim_status.config(text="Симуляция остановлена", foreground=self.colors['warning'])
        self.log_message("Автоматическая симуляция остановлена")

    def _simulation_loop(self):
        """Основной цикл симуляции: только создаём транзакции с фиксированной частотой"""
        while self.simulation_running:
            network = self.manager.get_network()
            if network:
                # Создаём случайную транзакцию
                self._create_random_transaction_in_thread(network)

            # Ждём следующий шаг
            time.sleep(TRANSACTION_INTERVAL)

    def _create_random_transaction_in_thread(self, network: BlockchainNetwork):
        """Создаёт случайную транзакцию в фоновом потоке"""
        # Выбираем случайных отправителя и получателя из списка участников (кроме System)
        participants = [p for p in self.participants if p != "System"]
        sender = random.choice(participants)
        receiver = random.choice([p for p in participants if p != sender])
        amount = Decimal(str(random.randint(1, 20)))  # случайная сумма от 1 до 20

        # Проверяем, есть ли доступный баланс (учитываем pending)
        available = network.get_available_balance(sender)
        if available < amount:
            # Если недостаточно, пробуем меньшую сумму
            if available > 0:
                amount = min(amount, available)
            else:
                return  # ничего не делаем

        # Добавляем транзакцию
        success = network.add_transaction(sender, receiver, amount)
        if success:
            # Обновляем интерфейс через очередь
            self.update_queue.put((self._on_auto_transaction, (network, sender, receiver, amount)))

    def _on_auto_transaction(self, network, sender, receiver, amount):
        """Обработчик автоматической транзакции (обновление GUI и вывод вычислений)"""
        self.log_message(f"[Авто] Транзакция: {sender} -> {receiver}: {amount}")

        # Выводим последние вычисления, связанные с этой транзакцией
        for calc in network.get_calculation_logs(limit=10):
            self.log_calculation(calc)

        self.show_network_info()
        self.update_visualization()

        # Проверяем размер мемпула
        with network.lock:
            pending_count = len(network.pending_transactions)
        if pending_count >= MEMPOOL_LIMIT:
            self._schedule_mining(network)

    def _schedule_mining(self, network):
        """Планирует запуск майнинга через MINING_DELAY секунд, если ещё не запланировано"""
        with self.schedule_lock:
            if self.mining_scheduled:
                return
            self.mining_scheduled = True

        # Запускаем таймер
        timer = threading.Timer(MINING_DELAY, self._execute_mining, args=(network,))
        timer.daemon = True
        timer.start()
        self.log_message(f"[Авто] Достигнуто {MEMPOOL_LIMIT} транзакций, майнинг через {MINING_DELAY} сек")

    def _execute_mining(self, network):
        """Выполняет майнинг (вызывается таймером)"""
        # Сброс флага планирования
        with self.schedule_lock:
            self.mining_scheduled = False

        # Захватываем блокировку майнинга, чтобы не запустить параллельно
        if not self.mining_lock.acquire(blocking=False):
            self.log_message("[Авто] Майнинг уже выполняется, пропускаем")
            return

        try:
            # Выбираем случайного майнера
            miners = ["Miner01", "Miner02", "Alice", "Bob", "Charlie"]
            miner = random.choice(miners)
            # Запускаем майнинг (синхронно в этом потоке)
            success, steps = network.mine_pending_transactions(miner)
            if success:
                self.update_queue.put((self._on_auto_mine_complete, (network, miner, steps)))
            else:
                self.update_queue.put((self.log_message, ("[Авто] Майнинг не удался (нет транзакций?)",)))
        finally:
            self.mining_lock.release()

    def _on_auto_mine_complete(self, network: BlockchainNetwork, miner: str, steps: List[str]):
        """Обработчик завершения автоматического майнинга"""
        self.log_message(f"[Авто] Блок создан майнером {miner}")

        # Выводим все шаги майнинга
        for step in steps:
            self.log_calculation(step)
        # Также выводим последние вычисления из лога сети (на всякий случай)
        for calc in network.get_calculation_logs(limit=20):
            self.log_calculation(calc)

        self.show_network_info()
        self.show_blocks()
        self.show_statistics()
        self.update_visualization()

    # ========== ОСТАЛЬНЫЕ МЕТОДЫ ==========
    def process_updates(self):
        """Обрабатывает обновления из очереди"""
        try:
            while True:
                func, args = self.update_queue.get_nowait()
                func(*args)
        except queue.Empty:
            pass
        self.root.after(100, self.process_updates)

    def log_message(self, message: str):
        """Добавляет сообщение в лог"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)

    def log_calculation(self, message: str):
        """Добавляет сообщение в лог вычислений"""
        if self.show_calculations.get():
            self.calc_text.insert(tk.END, f"{message}\n")
            self.calc_text.see(tk.END)

    def update_status(self, message: str):
        """Обновляет статусную строку"""
        self.status_var.set(message)

    def create_network(self):
        """Создает новую блокчейн-сеть"""
        name = self.network_name_var.get()
        use_mining = self.use_mining_var.get()
        difficulty = self.difficulty_var.get() if use_mining else 0

        if not name:
            messagebox.showerror("Ошибка", "Введите имя сети")
            return

        success = self.manager.create_network(name, use_mining, difficulty)

        if success:
            self.update_network_list()
            self.show_network_info()

            mode = "с майнингом" if use_mining else "без майнинга"
            diff_info = f", сложность: {difficulty}" if use_mining else ""
            self.log_message(f"Создана новая сеть: '{name}' (режим: {mode}{diff_info})")
            self.update_status(f"Сеть '{name}' создана в режиме {mode}")

            # Показываем начальные балансы в новой сети
            network = self.manager.get_network(name)
            if network:
                self.log_message(f"В сети '{name}' установлены начальные балансы:")
                for user in ["Alice", "Bob", "Charlie", "David", "Eve", "Miner01", "Miner02"]:
                    balance = network.get_balance(user)
                    self.log_message(f"  {user}: {balance}")
        else:
            messagebox.showerror("Ошибка", f"Сеть с именем '{name}' уже существует")

    def update_network_list(self):
        """Обновляет список сетей"""
        self.network_listbox.delete(0, tk.END)
        self.network_display_map.clear()

        for name, network in self.manager.networks.items():
            is_active = (name == self.manager.active_network)
            prefix = "● " if is_active else "  "
            mode_icon = "⚡" if not network.use_mining else "⛏"
            display_text = f"{prefix}{mode_icon} {name}"

            self.network_listbox.insert(tk.END, display_text)
            self.network_display_map[display_text] = name

    def on_network_select(self, event):
        """Обработчик выбора сети"""
        selection = self.network_listbox.curselection()
        if selection:
            index = selection[0]
            display_text = self.network_listbox.get(index)

            if display_text in self.network_display_map:
                name = self.network_display_map[display_text]

                if name in self.manager.networks:
                    if self.manager.switch_network(name):
                        self.update_network_list()
                        self.show_network_info()
                        self.show_blocks()
                        self.show_statistics()
                        self.log_message(f"Переключено на сеть: '{name}'")
                        self.update_visualization()

    def switch_network(self):
        """Переключает активную сеть"""
        selection = self.network_listbox.curselection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите сеть из списка")
            return

        index = selection[0]
        display_text = self.network_listbox.get(index)

        if display_text in self.network_display_map:
            name = self.network_display_map[display_text]

            if self.manager.switch_network(name):
                self.update_network_list()
                self.show_network_info()
                self.show_blocks()
                self.show_statistics()
                self.update_visualization()

    def delete_network(self):
        """Удаляет выбранную сеть"""
        selection = self.network_listbox.curselection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите сеть для удаления")
            return

        index = selection[0]
        display_text = self.network_listbox.get(index)

        if display_text in self.network_display_map:
            name = self.network_display_map[display_text]

            if messagebox.askyesno("Подтверждение", f"Удалить сеть '{name}'?"):
                del self.manager.networks[name]
                del self.network_display_map[display_text]

                if self.manager.active_network == name:
                    self.manager.active_network = list(self.manager.networks.keys())[0] if self.manager.networks else None

                self.update_network_list()
                self.show_network_info()
                self.show_blocks()
                self.show_statistics()
                self.log_message(f"Сеть '{name}' удалена")
                self.update_visualization()

    def show_network_info(self):
        """Показывает информацию о текущей сети"""
        network = self.manager.get_network()
        if not network:
            self.network_info_text.delete(1.0, tk.END)
            self.network_info_text.insert(1.0, "Нет активной сети")
            return

        info = network.get_chain_info()

        self.network_info_text.delete(1.0, tk.END)

        text = f"""Сеть: {info['name']}
Режим: {info['mode']}
Цепь: {info['length']} блоков
Сложность: {info['difficulty']}
Транзакций в ожидании: {info['pending_transactions']}
Статус: {'✓ ВАЛИДНА' if info['valid'] else '✗ НЕВАЛИДНА'}

БАЛАНСЫ (доступные / общие):
"""

        # Показываем балансы всех участников
        participants = ["Alice", "Bob", "Charlie", "David", "Eve", "Miner01", "Miner02"]
        for participant in participants:
            available = network.get_available_balance(participant)
            total = network.get_balance(participant)
            text += f"{participant}: {available:.2f} / {total:.2f}\n"

        self.network_info_text.insert(1.0, text)

    def create_quick_transaction(self, sender: str, receiver: str, amount: float):
        """Создает быструю транзакцию"""
        self.sender_var.set(sender)
        self.receiver_var.set(receiver)
        self.amount_var.set(amount)
        self.create_transaction()

    def create_transaction(self):
        """Создает новую транзакцию"""
        sender = self.sender_var.get()
        receiver = self.receiver_var.get()
        amount = Decimal(str(self.amount_var.get()))

        if not sender or not receiver:
            messagebox.showerror("Ошибка", "Введите отправителя и получателя")
            return

        if sender == receiver:
            messagebox.showerror("Ошибка", "Отправитель и получатель не могут быть одинаковыми")
            return

        if amount <= Decimal('0'):
            messagebox.showerror("Ошибка", "Сумма должна быть положительной")
            return

        network = self.manager.get_network()
        if not network:
            messagebox.showerror("Ошибка", "Нет активной сети")
            return

        # Показываем вычисления
        self.log_calculation(f"\n{'=' * 60}")
        self.log_calculation(f"СОЗДАНИЕ ТРАНЗАКЦИИ")
        self.log_calculation(f"Отправитель: {sender}")
        self.log_calculation(f"Получатель: {receiver}")
        self.log_calculation(f"Сумма: {amount}")

        success = network.add_transaction(sender, receiver, amount)

        if success:
            # Показываем вычисления из лога сети
            for calc in network.get_calculation_logs(limit=10):
                self.log_calculation(calc)

            self.log_message(f"Транзакция создана: {sender} -> {receiver}: {amount}")
            self.update_status(f"Транзакция добавлена: {amount} от {sender} к {receiver}")
            self.show_network_info()
            self.update_visualization()  # обновляем визуализацию
        else:
            messagebox.showerror("Ошибка", "Не удалось создать транзакцию. Проверьте баланс.")

    def start_mining(self):
        """Запускает процесс майнинга/создания блока в отдельном потоке"""
        miner = self.miner_var.get()

        if not miner:
            messagebox.showerror("Ошибка", "Введите адрес майнера/создателя")
            return

        network = self.manager.get_network()
        if not network:
            messagebox.showerror("Ошибка", "Нет активной сети")
            return

        # Проверяем, есть ли транзакции для обработки
        if not network.pending_transactions:
            if messagebox.askyesno("Подтверждение",
                                   "Нет ожидающих транзакций. Создать пустой блок?"):
                # Добавляем тестовую транзакцию
                network.add_transaction("System", miner, Decimal('0.1'))
            else:
                return

        # Запуск в отдельном потоке
        thread = threading.Thread(target=self.mine_block_thread, args=(network, miner))
        thread.daemon = True
        thread.start()

        mode = "майнинг" if network.use_mining else "создание"
        self.mining_status.config(text=f"{mode.capitalize()} запущено...", foreground=self.colors['warning'])
        self.update_status(f"{mode.capitalize()} запущено {miner}")

        # Показываем начало процесса
        self.log_calculation(f"\n{'=' * 60}")
        self.log_calculation(f"НАЧАЛО {'МАЙНИНГА' if network.use_mining else 'СОЗДАНИЯ'} БЛОКА")
        self.log_calculation(f"Сеть: {network.name}")
        self.log_calculation(f"{'Майнер' if network.use_mining else 'Создатель'}: {miner}")
        self.log_calculation(f"Транзакций в очереди: {len(network.pending_transactions)}")

    def mine_block_thread(self, network: BlockchainNetwork, miner: str):
        """Поток для майнинга/создания блока"""
        success, mining_steps = network.mine_pending_transactions(miner)

        # Обновление интерфейса через очередь
        self.update_queue.put((self.on_mining_complete, (network, miner, success, mining_steps)))

    def on_mining_complete(self, network: BlockchainNetwork, miner: str, success: bool, mining_steps: List[str]):
        """Обработчик завершения майнинга"""
        mode = "майнинг" if network.use_mining else "создание"

        if success:
            # Показываем все шаги вычислений
            self.log_calculation(f"\n{'=' * 60}")
            self.log_calculation(f"{'МАЙНИНГ' if network.use_mining else 'СОЗДАНИЕ'} ЗАВЕРШЕНО")
            for step in mining_steps:
                self.log_calculation(step)

            # Показываем вычисления из лога сети
            for calc in network.get_calculation_logs(limit=20):
                self.log_calculation(calc)

            self.mining_status.config(text=f"{mode.capitalize()} завершено успешно!",
                                     foreground=self.colors['success'])
            self.log_message(f"Блок успешно {'добыт' if network.use_mining else 'создан'} майнером {miner}")
            self.update_status(f"Новый блок {'добыт' if network.use_mining else 'создан'} {miner}")
        else:
            self.mining_status.config(text=f"{mode.capitalize()} не удалось",
                                     foreground=self.colors['error'])
            self.log_message(f"{mode.capitalize()} блока не удалось")

        self.show_network_info()
        self.show_blocks()
        self.show_statistics()
        self.update_visualization()

    def verify_network(self):
        """Проверяет целостность активной сети"""
        network = self.manager.get_network()
        if not network:
            messagebox.showerror("Ошибка", "Нет активной сети")
            return

        # Показываем процесс проверки
        self.log_calculation(f"\n{'=' * 60}")
        self.log_calculation(f"ПРОВЕРКА ЦЕЛОСТНОСТИ СЕТИ: {network.name}")

        is_valid, message, steps = network.is_chain_valid()

        # Показываем все шаги проверки
        for step in steps:
            self.log_calculation(step)

        color = self.colors['success'] if is_valid else self.colors['error']
        self.mining_status.config(text=message, foreground=color)

        self.log_message(f"Проверка цепи: {message}")
        self.update_status(message)

        if is_valid:
            messagebox.showinfo("Проверка цепи", f"Цепь сети '{network.name}' валидна!")
        else:
            messagebox.showerror("Проверка цепи", f"Ошибка в цепи: {message}")

    def verify_all_networks(self):
        """Проверяет целостность всех сетей"""
        results = self.manager.validate_all_networks()

        # Показываем вычисления
        self.log_calculation(f"\n{'=' * 60}")
        self.log_calculation(f"ПРОВЕРКА ВСЕХ СЕТЕЙ")

        report = "Результаты проверки всех сетей:\n"
        all_valid = True

        for name, is_valid, message, steps in results:
            status = "✓ Валидна" if is_valid else "✗ Невалидна"
            report += f"\n{name}: {status}\n  {message}"
            if not is_valid:
                all_valid = False

            # Показываем шаги проверки для каждой сети
            self.log_calculation(f"\nСеть: {name}")
            for step in steps[-10:]:  # Последние 10 шагов
                self.log_calculation(step)

        self.log_message("Проверка всех сетей завершена")
        self.update_status(f"Проверено {len(results)} сетей, все валидны" if all_valid else "Найдены ошибки в сетях")

        messagebox.showinfo("Проверка всех сетей", report)

    def show_all_balances(self):
        """Показывает балансы всех участников во всех сетях"""
        self.log_message("\n=== БАЛАНСЫ ВО ВСЕХ СЕТЯХ ===")

        participants = ["Alice", "Bob", "Charlie", "David", "Eve", "Miner01", "Miner02"]

        for name, network in self.manager.networks.items():
            self.log_message(f"\nСеть: {name}")
            for participant in participants:
                balance = network.get_balance(participant)
                self.log_message(f"  {participant}: {balance:.2f}")

    def show_blocks(self):
        """Отображает блоки цепи"""
        network = self.manager.get_network()
        if not network:
            self.blocks_text.delete(1.0, tk.END)
            self.blocks_text.insert(1.0, "Нет активной сети")
            return

        self.blocks_text.delete(1.0, tk.END)

        # Показываем все блоки
        for block in network.chain:
            block_dict = block.to_dict()

            block_text = f"""{'=' * 60}
БЛОК #{block_dict['index']}
Хэш: {block_dict['hash'][:16]}...
Предыдущий: {block_dict['previous_hash'][:16]}...
Время: {block_dict['time_str']}
Nonce: {block_dict['nonce']}
Транзакций: {len(block_dict['transactions'])}
"""
            for tx in block_dict['transactions'][:3]:  # Показываем только первые 3
                block_text += f"  {tx['sender'][:6]}... → {tx['receiver'][:6]}...: {tx['amount']}\n"

            if len(block_dict['transactions']) > 3:
                block_text += f"  ... и еще {len(block_dict['transactions']) - 3}\n"

            block_text += "\n"
            self.blocks_text.insert(tk.END, block_text)

        self.blocks_text.see(tk.END)

    def show_statistics(self):
        """Показывает статистику сети"""
        network = self.manager.get_network()
        if not network:
            self.stats_text.delete(1.0, tk.END)
            self.stats_text.insert(1.0, "Нет активной сети")
            return

        self.stats_text.delete(1.0, tk.END)

        stats = network.get_chain_info()

        text = f"""СТАТИСТИКА СЕТИ: {stats['name']}

ОСНОВНАЯ ИНФОРМАЦИЯ:
• Режим: {stats['mode']}
• Длина цепи: {stats['length']} блоков
• Сложность: {stats['difficulty']}
• Цепь валидна: {'Да' if stats['valid'] else 'Нет'}
• Транзакций в ожидании: {stats['pending_transactions']}

СТАТИСТИКА МАЙНЕРОВ:
• Всего майнеров: {stats['total_miners']}
"""

        # Информация о майнерах
        if network.miners:
            text += "\nМАЙНЕРЫ:\n"
            for miner, data in network.miners.items():
                text += f"• {miner}: {data['blocks_mined']} блоков\n"

        # Балансы
        text += f"\nБАЛАНСЫ (доступные / общие):\n"
        participants = ["Alice", "Bob", "Charlie", "David", "Eve", "Miner01", "Miner02"]
        for participant in participants:
            available = network.get_available_balance(participant)
            total = network.get_balance(participant)
            text += f"• {participant}: {available:.2f} / {total:.2f}\n"

        self.stats_text.insert(1.0, text)

    # ========== МЕТОДЫ ВИЗУАЛИЗАЦИИ ==========
    def update_visualization(self):
        """Обновляет визуализацию сети на канве"""
        self.canvas.delete("all")
        network = self.manager.get_network()
        if not network:
            self.canvas.create_text(400, 300, text="Нет активной сети", font=('Arial', 20))
            self.root.after(1000, self.update_visualization)
            return

        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 10:
            w, h = 800, 600

        # Располагаем участников по кругу
        participants = [p for p in self.participants if p != "System"]  # System не показываем
        num_nodes = len(participants)
        center_x, center_y = w // 2, h // 2
        radius = min(w, h) * 0.35
        angles = [i * (2 * math.pi / num_nodes) for i in range(num_nodes)]

        positions = {}
        for i, participant in enumerate(participants):
            x = center_x + radius * math.cos(angles[i])
            y = center_y + radius * math.sin(angles[i])
            positions[participant] = (x, y)

        # Рисуем узлы
        for participant, (x, y) in positions.items():
            color = self.node_colors[participant]
            self.canvas.create_oval(x-25, y-25, x+25, y+25, fill=color, outline='black', width=2)
            self.canvas.create_text(x, y, text=participant, font=('Arial', 10, 'bold'))

            # Отображаем доступный баланс
            available = network.get_available_balance(participant)
            total = network.get_balance(participant)
            self.canvas.create_text(x, y+35, text=f"{available:.1f}", font=('Arial', 9))
            if available < total:
                self.canvas.create_text(x, y+50, text=f"(общ:{total:.1f})", font=('Arial', 7), fill='gray')

        # Рисуем транзакции из мемпула (стрелки)
        with network.lock:
            pending = network.pending_transactions.copy()
        for tx in pending:
            if tx.sender in positions and tx.receiver in positions:
                x1, y1 = positions[tx.sender]
                x2, y2 = positions[tx.receiver]
                # Рисуем стрелку с меткой суммы
                self.canvas.create_line(x1, y1, x2, y2, fill='red', width=2, arrow=tk.LAST)
                mid_x = (x1 + x2) / 2
                mid_y = (y1 + y2) / 2
                self.canvas.create_text(mid_x, mid_y, text=f"{tx.amount:.1f}", fill='red', font=('Arial', 8, 'bold'))

        # Подпись
        self.canvas.create_text(10, 10, anchor=tk.NW, text=f"Сеть: {network.name} | Ожидающих транзакций: {len(pending)}", font=('Arial', 12))

        # Пояснение
        self.canvas.create_text(w-10, h-10, anchor=tk.SE,
                                text="Красные стрелки - ожидающие транзакции (в мемпуле).\nПри 10 транзакциях через 1 сек запускается майнинг.",
                                font=('Arial', 10), fill='gray')

        # Планируем следующее обновление
        self.root.after(2000, self.update_visualization)


# ========== ОСНОВНАЯ ФУНКЦИЯ ==========
def main():
    """Основная функция программы"""
    # Создание графического интерфейса
    root = tk.Tk()
    app = BlockchainGUI(root)

    # Добавление начальной информации
    app.log_message("=" * 60)
    app.log_message("МУЛЬТИСЕТЕВОЙ БЛОКЧЕЙН СИМУЛЯТОР С АВТОМАТИЧЕСКОЙ СИМУЛЯЦИЕЙ")
    app.log_message("=" * 60)
    app.log_message("Особенности:")
    app.log_message("• Детальное отображение ВСЕХ вычислений")
    app.log_message("• Режимы работы: С майнингом и БЕЗ майнинга")
    app.log_message("• Все участники имеют начальные средства")
    app.log_message("• Невозможно потратить больше доступного баланса (учёт неподтверждённых)")
    app.log_message("• Возможность создавать несколько сетей")
    app.log_message("• Полная проверка целостности цепей")
    app.log_message("• Визуализация сети: узлы и ожидающие транзакции")
    app.log_message("• АВТОМАТИЧЕСКАЯ СИМУЛЯЦИЯ: случайные переводы каждые {:.1f} сек".format(TRANSACTION_INTERVAL))
    app.log_message("• При накоплении {} транзакций через {:.1f} сек запускается майнинг".format(MEMPOOL_LIMIT, MINING_DELAY))
    app.log_message("")
    app.log_message("ВАЖНО: Транзакции сначала попадают в мемпул (ожидание).")
    app.log_message("Чтобы деньги перешли, необходимо создать блок (майнинг).")
    app.log_message("Созданы сети по умолчанию:")
    app.log_message("1. Быстрая сеть (без майнинга)")
    app.log_message("2. Сеть с майнингом (сложность: 2)")
    app.log_message("")
    app.log_message("Запустите симуляцию и наблюдайте за процессом!")
    app.log_message("=" * 60)

    root.mainloop()


if __name__ == "__main__":
    main()