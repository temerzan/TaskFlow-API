
from battle import (
    calculate_average,
    is_palindrome,
    count_vowels,
    multiply_all,
    find_max_index
)


# Баг 1
def test_calculate_average():
    assert calculate_average([2, 4, 6]) == 4


# Баг 2
def test_calculate_average_empty():
    assert calculate_average([]) == 0


# Баг 3
def test_palindrome():
    assert is_palindrome("А роза упала на лапу Азора") is True


# Баг 4
def test_empty_palindrome():
    assert is_palindrome("") is False


# Баг 5
def test_count_vowels():
    assert count_vowels("молоко") == 3


# Баг 6
def test_multiply_all():
    assert multiply_all([1, 2, 3], 2) == [2, 4, 6]


# Баг 7
def test_find_max_index():
    assert find_max_index([1, 9, 3]) == 1


# Баг 8
def test_find_max_index_empty():
    assert find_max_index([]) == -1
