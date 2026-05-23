import time
from enum import Enum
from dataclasses import dataclass
from typing import List, Generator


class HealthStatus(Enum):
    HEALTHY = "Здоровий (а)"
    SICK = "Хворий (а)"
    QUARANTINE = "На карантині"


@dataclass
class ShelterConfig:
    shelter_name: str
    location: str
    max_capacity: int


class ExpenseCalculator:
    """Функтор, що розраховує вартість утримання тварини та зберігає внутрішній стан викликів."""
    
    def __init__(self, base_rate: float):
        self.base_rate = base_rate
        self.calculations_made = 0  # Зберігаємо лічильник викликів між запитами

    def __call__(self, animal, days: int) -> float:
        self.calculations_made += 1
        
        # Додатковий коефіцієнт залежно від стану здоров'я тварини
        multiplier = 1.5 if animal._status == HealthStatus.SICK else 1.0
        return self.base_rate * days * multiplier


class Animal:
    def __init__(self, name: str, age: int, status: HealthStatus = HealthStatus.HEALTHY):
        self._name = name
        self._age = age
        self._status = status
        self._is_adoptable = True if status == HealthStatus.HEALTHY else False

    @property
    def name(self) -> str:
        return self._name

    @property
    def age(self) -> int:
        return self._age

    def __str__(self) -> str:
        adopt_status = "доступно" if self._is_adoptable else "недоступно"
        return f"Ім'я: {self._name}, Вік: {self._age}, Стан: {self._status.value} ({adopt_status})"

    def get_info(self) -> str:
        return self.__str__()

    def __add__(self, years: int) -> "Animal":
        # Магічний метод _add_: повертає новий об'єкт того самого типу зі збільшеним на years віком
        if not isinstance(years, int):
            raise TypeError("Можна додавати лише ціле число років!")
        new_obj = self.__class__.__new__(self.__class__)
        new_obj.__dict__ = self.__dict__.copy()
        new_obj._age = min(self._age + years, 30)  # межа валідації залишається
        return new_obj


class Dog(Animal):
    def __init__(self, name: str, age: int, breed: str, status: HealthStatus = HealthStatus.HEALTHY):
        super().__init__(name, age, status)
        self._breed = breed

    def get_info(self) -> str:
        return f"[СОБАКА] {super().get_info()}, Порода: {self._breed}"


class Cat(Animal):
    def __init__(self, name: str, age: int, is_indoor: bool, status: HealthStatus = HealthStatus.HEALTHY):
        super().__init__(name, age, status)
        self._is_indoor = is_indoor

    def get_info(self) -> str:
        type_str = "Домашній" if self._is_indoor else "Вуличний"
        return f"[КІТ] {super().get_info()}, Тип: {type_str}"


class Exotic(Animal):
    def __init__(self, name: str, age: int, origin: str, status: HealthStatus = HealthStatus.HEALTHY):
        super().__init__(name, age, status)
        self._origin = origin

    def get_info(self) -> str:
        return f"[ЕКЗОТ] {super().get_info()}, Країна: {self._origin}"


class QuarantineFilterIterator:
    """Окремий клас-ітератор, який перебирає колекцію притулку та повертає лише тварин на карантині."""
    
    def __init__(self, animals: List[Animal]):
        self.animals = animals
        self.index = 0

    def __iter__(self):
        return self

    def __next__(self) -> Animal:
        while self.index < len(self.animals):
            animal = self.animals[self.index]
            self.index += 1
            # Повертаємо об'єкт лише якщо його статус відповідає QUARANTINE
            if animal._status == HealthStatus.QUARANTINE:
                return animal
        raise StopIteration


class Shelter:
    def __init__(self, config: ShelterConfig, base_rate: float = 50.0):
        self._animals: List[Animal] = []
        self.config = config
        self.cost_calculator = ExpenseCalculator(base_rate)  # Композиція функтора

    def add_animal(self, animal: Animal):
        if len(self._animals) >= self.config.max_capacity:
            print(f"[Помилка] Притулок заповнений! Не вдалося додати {animal.name}")
            return
        self._animals.append(animal)
        print(f"Успішно додано: {animal.name}")

    def __len__(self) -> int:
        return len(self._animals)


    def get_quarantine_animals(self) -> QuarantineFilterIterator:
        return QuarantineFilterIterator(self._animals)


    def generate_animals_by_pages(self, page_size: int) -> Generator[List[Animal], None, None]:
        """Генератор, який 'ліниво' видає список тварин порціями (сторінками) через yield."""
        for i in range(0, len(self._animals), page_size):
            yield self._animals[i:i + page_size]


class QuarantineSession:
    def __init__(self, animal: Animal, timeout_seconds: int):
        self._animal = animal
        self._timeout_seconds = timeout_seconds
        self._start_time = 0.0

    def __enter__(self) -> "QuarantineSession":
        self._start_time = time.time()
        self._animal._status = HealthStatus.QUARANTINE
        self._animal._is_adoptable = False
        print(f"\n -> [ENTER] Карантин розпочато для {self._animal.name}...")
        return self

    def __exit__(self, exc_type, exc_val, traceback) -> bool:
        elapsed = time.time() - self._start_time
        if elapsed > self._timeout_seconds:
            # Сценарій Time-Out
            print(f" <- [EXIT] Час вийшов (elapsed: {elapsed:.1f} сек). Статус тварини залишено: {self._animal._status.value}.")
        else:
            self._animal._status = HealthStatus.HEALTHY
            self._animal._is_adoptable = True
            print(f" <- [EXIT] Карантин завершено вчасно (elapsed: {elapsed:.1f} сек). Статус: {self._animal._status.value}.")
        return False

if __name__ == "__main__":
    # Створення конфігурації та притулку
    config = ShelterConfig(shelter_name="Вінницький Центр Адопції", location="ВНТУ", max_capacity=10)
    my_shelter = Shelter(config, base_rate=60.0)

    # Створення тестового набору тварин
    dog1 = Dog("Рекс", 3, "Лабрадор")
    dog2 = Dog("Барон", 7, "Вівчарка")
    cat1 = Cat("Мурка", 1, is_indoor=True)
    cat2 = Cat("Сірко", 5, is_indoor=False, status=HealthStatus.SICK)
    exotic1 = Exotic("Кеша", 2, "Бразилія")

    print("--- 1. Додавання тварин до бази ---")
    my_shelter.add_animal(dog1)
    my_shelter.add_animal(dog2)
    my_shelter.add_animal(cat1)
    my_shelter.add_animal(cat2)
    my_shelter.add_animal(exotic1)

    print(f"\nКількість тварин у притулку (__len__): {len(my_shelter)}")

    print("\n--- 2. Демонстрація роботи Функтора (ExpenseCalculator) ---")
    # Розраховуємо витрати на утримання для різних тварин
    cost_rex = my_shelter.cost_calculator(dog1, days=10)
    cost_sirko = my_shelter.cost_calculator(cat2, days=10) # для хворої тварини діє коефіцієнт 1.5
    
    print(f"Витрати на утримання {dog1.name} за 10 днів: {cost_rex} грн.")
    print(f"Витрати на утримання {cat2.name} (хворий) за 10 днів: {cost_sirko} грн.")
    print(f"Функтор використано разів: {my_shelter.cost_calculator.calculations_made}")

    print("\n--- 3. Переведення тварин на Карантин (Контекстний менеджер з Лаб 4) ---")
    # Тварина 1 проходить успішно (швидко)
    with QuarantineSession(dog1, timeout_seconds=2):
        print(f" [Дія] Огляд тварини {dog1.name}: {dog1.get_info()}")
        time.sleep(0.5)

    # Тварина 2 отримує Time-Out (перевищено ліміт часу)
    with QuarantineSession(dog2, timeout_seconds=1):
        print(f" [Дія] Тривала діагностика тварини {dog2.name}: {dog2.get_info()}")
        time.sleep(1.5)

    print("\n--- 4. Демонстрація роботи Кастомного Ітератора (QuarantineFilterIterator) ---")
    print("Тварини, які зараз перебувають у зоні карантину:")
    # Цикл for неявно працює через наш QuarantineFilterIterator
    for isolated_animal in my_shelter.get_quarantine_animals():
        print(f" -> Виявлено ізольовану тварину: {isolated_animal.get_info()}")

    print("\n--- 5. Демонстрація роботи Генератора (Пагінація за допомогою yield) ---")
    # Ліниво генеруємо сторінки виводу по 2 тварини на сторінку
    page_size = 2
    for page_num, animal_page in enumerate(my_shelter.generate_animals_by_pages(page_size), 1):
        print(f"Сторінка {page_num}: {[animal.name for animal in animal_page]}")

    print("\n--- 6. Демонстрація збереженого методу __add__ з Лаб 4 ---")
    older_rex = dog1 + 4
    print(f" Оригінал : {dog1.get_info()}")
    print(f" Майбутнє (+4 роки): {older_rex.get_info()}")