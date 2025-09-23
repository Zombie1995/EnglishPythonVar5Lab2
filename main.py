import csv
from fuzzywuzzy import fuzz

# ---------- Task 1: The number of records where the Title field string is longer than 30 characters ----------

def count_long_titles(file_path='books-en.csv') -> int:
    with open(file_path, 'r') as f:
        content = list(csv.DictReader(f, delimiter=';'))
        return sum(1 for record in content if len(record.get("Book-Title", "").strip()) > 30)




# ---------- Task 2: Search by author ----------

def print_books_table(books_data):
    """
    Выводит таблицу книг в консоль.
    Вспомогательная функция, т.к. если в чистом виде
    вывести массив обьектов, то будет некрасиво
    """
    if not books_data:
        print("No books to display")
        return
    
    # Определяем заголовки и их максимальную ширину
    headers = ['ISBN', 'Book-Title', 'Book-Author', 'Year-Of-Publication', 'Publisher', 'Downloads', 'Price']
    col_widths = {}
    
    # Вычисляем максимальную ширину для каждого столбца
    for header in headers:
        col_widths[header] = max(len(header), max(len(str(book.get(header, ''))) for book in books_data))
    
    # Печатаем заголовок
    header_row = " | ".join(header.ljust(col_widths[header]) for header in headers)
    print(header_row)
    print("-" * len(header_row))
    
    # Печатаем данные
    for book in books_data:
        row = " | ".join(str(book.get(header, '')).ljust(col_widths[header]) for header in headers)
        print(row)

def search_by_author(query: str, file_path='books-en.csv'):
    """
    Используем fuzzywuzzy для гибкого поиска
    """
    with open(file_path, 'r') as f:
        content = list(csv.DictReader(f, delimiter=';'))
        results = []
        for record in content:
            author = record.get("Book-Author", "")
            # Справа процент совпадения
            if fuzz.partial_ratio(query.lower(), author.lower()) >= 80:
                results.append(record)
        return results




# ---------- Task 3: Bibliographic generator ----------

def generate_bibliography(file_path='books-en.csv', output_file='bibliography.txt', count=20):
    """
    Generates bibliographic references and saves them to a text file with line numbering.
    Format: <author>. <title> - <year>
    """
    content = []

    with open(file_path, 'r') as f:
        content = list(csv.DictReader(f, delimiter=';'))
        
    # Take first 'count' records (arbitrary selection)
    selected_records = content[:count]
    
    bibliography_entries = []
    for record in selected_records:
        author = record.get("Book-Author", "Unknown Author").strip()
        title = record.get("Book-Title", "Unknown Title").strip()
        year = record.get("Year-Of-Publication", "Unknown Year").strip()
        
        entry = f"{author}. {title} - {year}"
        bibliography_entries.append(entry)
    
    # Save to file with line numbering
    with open(output_file, 'w', encoding='utf-8') as f:
        for entry in bibliography_entries:
            f.write(f"{entry}\n")

    print(f"Bibliography saved to {output_file}")
    return bibliography_entries




# ----- Task 4: currency.xml parser, Two separate lists: CharCode and Value -----

import xml.etree.ElementTree as ET

def parse_currency_xml(file_path='currency.xml'):
    """
    Parses currency.xml and returns two separate lists: CharCode and Value
    """
    tree = ET.parse(file_path)
    root = tree.getroot()
    
    char_codes = []
    values = []
    
    for valute in root.findall('Valute'):
        char_code = valute.find('CharCode')
        value = valute.find('Value')
        
        if char_code is not None:
            char_codes.append(char_code.text)
        
        if value is not None:
            # Как требовалось - type conversion
            values.append(float(value.text.replace(',', '.')))
    
    return char_codes, values




# ----------- Additional tasks -----------

def get_unique_publishers(file_path='books-en.csv'):
    """
    Returns a list of all publishers without repetitions
    """
    with open(file_path, 'r') as f:
        content = list(csv.DictReader(f, delimiter=';'))
        publishers = set()
        for record in content:
            publisher = record.get("Publisher", "").strip()
            if publisher:  # Only add non-empty publishers
                publishers.add(publisher)
        return list(publishers)

def get_most_popular_books(file_path='books-en.csv', count=20):
    """
    Returns the 20 most popular books based on Downloads field
    """
    with open(file_path, 'r') as f:
        content = list(csv.DictReader(f, delimiter=';'))
        
        # Для каждого обьекта обрабатываем Downloads в int
        valid_books = []
        for record in content:
            downloads_str = record.get("Downloads", "0").strip()
            try:
                downloads = int(downloads_str)
                record['Downloads'] = downloads
                valid_books.append(record)
            except ValueError:
                continue
        
        # Sort by downloads in descending order and take top 20
        sorted_books = sorted(valid_books, key=lambda x: x['Downloads'], reverse=True)
        return sorted_books[:count]

if __name__ == "__main__":
    # Task 1
    long_title_count = count_long_titles()
    print(f"Number of long titles (over 30 chars): {long_title_count}")

    # Task 2
    print("\n\n\n")
    author_query = "J.K. Rowling"
    found_books = search_by_author(author_query)
    print_books_table(found_books)

    # Task 3
    print("\n\n\n")
    bibliography = generate_bibliography()
    print("Bibliography generated")

    # Task 4
    print("\n\n\n")
    char_codes, values = parse_currency_xml()
    print("Currency CharCodes:", char_codes)
    print("Currency Values:", values)

    # Additional tasks
    print("\n\n\n")
    unique_publishers = get_unique_publishers()
    print(f"Unique publishers ({len(unique_publishers)}):", unique_publishers)
    popular_books = get_most_popular_books()
    print("Most popular books:")
    print_books_table(popular_books)