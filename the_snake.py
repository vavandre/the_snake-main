"""
Изгиб Питона — классическая игра "Змейка".

Файл содержит реализации классов GameObject, Apple и Snake,
а также функцию main(), запускающую игру с использованием Pygame.

Запуск:
    python snake.py

Управление:
    Стрелки: изменение направления движения (нельзя повернуть на 180°)
    Esc или закрыть окно: выход из игры

Код соответствует PEP8 и снабжён докстрингами.
"""

from __future__ import annotations

import random
import sys
from typing import List, Optional, Tuple

import pygame

# Константы игрового поля
GRID_SIZE = 20
SCREEN_WIDTH = 640
SCREEN_HEIGHT = 480
COLUMNS = SCREEN_WIDTH // GRID_SIZE
ROWS = SCREEN_HEIGHT // GRID_SIZE
GRID_WIDTH = COLUMNS
GRID_HEIGHT = ROWS

# Направления движения
UP = (0, -GRID_SIZE)
DOWN = (0, GRID_SIZE)
LEFT = (-GRID_SIZE, 0)
RIGHT = (GRID_SIZE, 0)

# Цвета (R, G, B)
BOARD_BACKGROUND_COLOR = (0, 0, 0)
SNAKE_COLOR = (0, 255, 0)
APPLE_COLOR = (255, 0, 0)

# Частота обновления (FPS)
FPS = 20

# Модульные переменные для экрана и часов
# Инициализируем pygame для тестов, но экран создадим в main()
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()

# Типы
Position = Tuple[int, int]
Direction = Tuple[int, int]


class GameObject:
    """
    Базовый класс для игровых объектов.

    Атрибуты
    --------
    position: Tuple[int, int]
        Позиция объекта в пикселях (координаты верхнего левого угла ячейки).
    body_color: Tuple[int, int, int]
        Цвет объекта в RGB.
    """

    def __init__(
        self,
        position: Optional[Position] = None,
        body_color: Optional[Tuple[int, int, int]] = None,
    ) -> None:
        """Инициализирует базовые атрибуты объекта.

        Если позиция не передана, используется центр экрана.
        """
        if position is None:
            # Центр сетки — кратный GRID_SIZE
            position = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.position: Position = position
        self.body_color: Tuple[int, int, int] = body_color or (255, 255, 255)

    def draw(self, surface: pygame.Surface) -> None:
        """Заглушка метода отрисовки: переопределяется в дочерних классах."""
        pass


class Apple(GameObject):
    """
    Класс для яблока на поле.

    Яблоко всегда занимает ровно одну ячейку игровой сетки.
    """

    def __init__(self) -> None:
        """Создаёт яблоко и размещает его в случайной позиции на поле."""
        super().__init__(body_color=APPLE_COLOR)
        self.randomize_position([])

    def randomize_position(self, occupied: List[Position]) -> None:
        """Устанавливает случайную позицию яблока,
        не пересекающуюся с occupied.

        Parameters
        ----------
        occupied : list
            Список занятых позиций (в пикселях), например сегментов змейки.
        """
        # Генерируем позицию в пределах сетки (координаты кратны GRID_SIZE)
        attempts = 0
        while True:
            x = random.randint(0, COLUMNS - 1) * GRID_SIZE
            y = random.randint(0, ROWS - 1) * GRID_SIZE
            pos = (x, y)
            # Не ставим яблоко на занятые клетки
            if pos not in occupied:
                self.position = pos
                return
            attempts += 1
            # На случай крайне малой свободной площади —
            # после большого числа попыток разрешаем поставить
            # в любую позицию (безопасностное поведение)
            if attempts > 10000:
                self.position = pos
                return

    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовывает яблоко как заполненный квадрат
        одного размера ячейки.
        """
        rect = pygame.Rect(
            self.position[0], self.position[1], GRID_SIZE, GRID_SIZE
        )
        pygame.draw.rect(surface, self.body_color, rect)


class Snake(GameObject):
    """
    Класс, реализующий поведение змейки.

    Атрибуты
    --------
    length : int
        Текущая длина змейки (в сегментах).
    positions : list[Tuple[int, int]]
        Список позиций сегментов змейки в пикселях; позиции кратны GRID_SIZE.
        positions[0] — позиция головы.
    direction : Tuple[int, int]
        Текущее направление движения (dx, dy),
        выраженное в пикселях за шаг.
    next_direction : Optional[Tuple[int, int]]
        Направление, которое будет применено при следующем
        обновлении (после проверки).
    last : Optional[Tuple[int, int]]
        Последняя удалённая позиция хвоста
        (нужна для стирания следа при отрисовке).
    body_color : Tuple[int, int, int]
        Цвет змейки.
    """

    # Возможные направления (в единичных клетках, умноженных на GRID_SIZE)
    UP: Direction = (0, -GRID_SIZE)
    DOWN: Direction = (0, GRID_SIZE)
    LEFT: Direction = (-GRID_SIZE, 0)
    RIGHT: Direction = (GRID_SIZE, 0)

    def __init__(self) -> None:
        """Инициализирует змейку в начальное состояние:
        одна голова в центре, движется вправо.
        """
        center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        super().__init__(position=center, body_color=SNAKE_COLOR)
        self.length: int = 1
        self.positions: List[Position] = [center]
        self.direction: Direction = RIGHT
        self.next_direction: Optional[Direction] = None
        self.last: Optional[Position] = None

    def get_head_position(self) -> Position:
        """Возвращает текущую позицию головы змейки."""
        return self.positions[0]

    def update_direction(self) -> None:
        """Применяет next_direction к direction, если это законный поворот.

        Запрещается менять направление на противоположное (180°).
        """
        if self.next_direction is None:
            return
        # Нельзя повернуть на 180° (сумма векторов равна 0)
        ndx, ndy = self.next_direction
        dx, dy = self.direction
        if (ndx + dx, ndy + dy) == (0, 0):
            # Игрок пытается повернуть против хода — игнорируем
            self.next_direction = None
            return
        self.direction = self.next_direction
        self.next_direction = None

    def move(self) -> None:
        """Перемещает змейку на одну ячейку в направлении self.direction.

        Логика:
        - вычислить новую голову (с учётом обёртки по краям)
        - проверить столкновение с собственным телом (кроме головы/шеи)
        - вставить новую голову в начало списка
        - если длина превышает self.length, удалить последний сегмент
          и сохранить его в self.last
        """
        head_x, head_y = self.get_head_position()
        dx, dy = self.direction
        new_x = (head_x + dx) % SCREEN_WIDTH
        new_y = (head_y + dy) % SCREEN_HEIGHT
        new_head = (new_x, new_y)

        # Проверка на самопересечение:
        # если новая голова попадает в positions[0:]
        # игнорируем positions[0] (текущую голову) и positions[1] (шею)
        # - согласно описанию
        if new_head in self.positions[2:]:
            # столкновение с собой — сброс
            self.reset()
            return

        # Вставляем новую голову
        self.positions.insert(0, new_head)

        # Если текущая длина списка больше требуемой - удаляем хвост
        if len(self.positions) > self.length:
            self.last = self.positions.pop()
        else:
            # змейка увеличилась; хвоста не было удалено —
            # last остаётся прежним
            self.last = None

    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовывает змейку и стирает её старую последнюю ячейку.

        Порядок действий:
        - если есть self.last, закрасить по нему фон (стираем хвост)
        - отрисовать все сегменты змейки
        """
        # Стираем след (если он есть)
        if self.last is not None:
            rect = pygame.Rect(
                self.last[0], self.last[1], GRID_SIZE, GRID_SIZE
            )
            pygame.draw.rect(surface, BOARD_BACKGROUND_COLOR, rect)
            self.last = None

        # Рисуем сегменты змейки
        for pos in self.positions:
            rect = pygame.Rect(
                pos[0], pos[1], GRID_SIZE, GRID_SIZE
            )
            pygame.draw.rect(surface, self.body_color, rect)

    def reset(self) -> None:
        """Сбрасывает змейку в начальное состояние.

        Длина устанавливается в 1, позиция — центр поля.
        Направление выбирается случайно из четырёх возможных направлений
        (чтобы каждое новое начало игры могло идти в произвольную сторону).
        """
        center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.length = 1
        self.positions = [center]
        self.direction = random.choice([UP, DOWN, LEFT, RIGHT])
        self.next_direction = None
        self.last = None


def handle_keys(snake: Snake, event: pygame.event.Event) -> None:
    """Обрабатывает нажатие клавиш направления и обновляет next_direction.

    Parameters
    ----------
    snake : Snake
        Экземпляр змейки, у которого будет установлено
        свойство next_direction.
    event : pygame.event.Event
        Событие, полученное из очереди событий Pygame.
    """
    if event.type != pygame.KEYDOWN:
        return

    if event.key == pygame.K_UP:
        snake.next_direction = UP
    elif event.key == pygame.K_DOWN:
        snake.next_direction = DOWN
    elif event.key == pygame.K_LEFT:
        snake.next_direction = LEFT
    elif event.key == pygame.K_RIGHT:
        snake.next_direction = RIGHT
    elif event.key == pygame.K_ESCAPE:
        pygame.quit()
        sys.exit()


def main() -> None:
    """Главная функция — инициализация Pygame,
    создание объектов и основной игровой цикл.
    """
    global screen, clock
    # pygame.init() уже вызван на уровне модуля
    # Обновляем screen для корректной работы в main
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Изгиб Питона")
    # clock уже создан на уровне модуля

    # Создаём объекты игры
    snake = Snake()
    apple = Apple()

    # Размещаем яблоко так, чтобы оно не оказалось на змейке
    apple.randomize_position(snake.positions)

    running = True

    while running:
        # Обработка событий
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                handle_keys(snake, event)

        # Обновляем направление только один раз перед перемещением
        snake.update_direction()

        # Двигаем змейку
        snake.move()

        # Проверка — съела ли змейка яблоко
        if snake.get_head_position() == apple.position:
            # Увеличиваем длину и перемещаем яблоко на новое место
            snake.length += 1
            apple.randomize_position(snake.positions)

        # Отрисовка
        # Заполняем фон — это "стиpaет" старые следы полностью
        screen.fill(BOARD_BACKGROUND_COLOR)

        apple.draw(screen)
        snake.draw(screen)

        pygame.display.update()

        # Ограничиваем число итераций в секунду
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()