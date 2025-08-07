import utils

def connect_to_database(name='database.db'):
    import sqlite3
    return sqlite3.connect(name, check_same_thread=False)

# def seed_admin_user(connection):
#     admin_username = 'admin'
#     admin_password = 'admin'

#     # Check if admin user exists
#     admin_user = get_user(connection, admin_username)
#     if not admin_user:
#         add_user(connection, admin_username, admin_password)
#         print("Admin user seeded successfully.")

def init_movies_table(connection):
    cursor = connection.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            genre TEXT NOT NULL,
            release_year INTEGER,
            director TEXT,
            rating REAL,
            description TEXT,
            poster text,
            price real
        )
    ''')

    connection.commit()
    
def init_users_table(connection):
    cursor = connection.cursor()

    cursor.execute('''
		CREATE TABLE IF NOT EXISTS users (
			id INTEGER PRIMARY KEY AUTOINCREMENT,
			username TEXT NOT NULL UNIQUE,
			password TEXT NOT NULL
		)
	''')
    connection.commit() 
def add_user(connection, username, password):
    cursor = connection.cursor()
    hashed_password = utils.hash_password(password)
    query = '''INSERT INTO users (username, password) VALUES (?, ?)'''
    cursor.execute(query, (username, hashed_password))
    connection.commit()
    
    
def get_user(connection, username):
    cursor = connection.cursor()
    query = '''SELECT * FROM users WHERE username = ?'''
    cursor.execute(query, (username,))
    return cursor.fetchone()


def seed_admin_user(connection):
    admin_username = 'admin'
    admin_password = 'admin'

    # Check if admin user exists
    admin_user = get_user(connection, admin_username)
    if not admin_user:
        add_user(connection, admin_username, admin_password)
        print("Admin user seeded successfully.")
    

def convert_to_json(cursor, rows):
    columns = [description[0] for description in cursor.description]  # Get column names
    json_data = [dict(zip(columns, row)) for row in rows]  # Zip column names with row values
    return json_data

def add_movie(connection, title, category,release_year,director, rating, description,image,movie_price):
    cursor = connection.cursor()
    query = '''
        INSERT INTO movies (title, genre, release_year, director, rating, description, poster, price) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    '''
    cursor.execute(query, (title, category,release_year,director, rating, description,image,movie_price))
    connection.commit()

def get_all_movies(connection):
    cursor = connection.cursor()
    query = '''
        SELECT id, title, rating, poster, price  
        FROM movies
    '''
    cursor.execute(query)
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]  # Get column names
    movies = [dict(zip(columns, row)) for row in rows]  # Zip column names with row values
    return movies



def get_movie_details(connection, movie_id):
    cursor = connection.cursor()
    query = '''SELECT *   FROM movies where id=?'''
    cursor.execute(query,(movie_id,))
    movie = cursor.fetchone()
    if movie:
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, movie))

def clear_movies(connection):
    cursor = connection.cursor()
    query = '''DELETE FROM movies'''
    cursor.execute(query)
    connection.commit()

def delete_movie(connection, movie_id):
    cursor = connection.cursor()
    query = '''DELETE FROM movies where id=?'''
    cursor.execute(query,(movie_id,))
    connection.commit()
    return cursor.rowcount
    

def search_movies(connection, search_title):
    cursor = connection.cursor()
    query = '''SELECT * FROM movies WHERE lower(title) LIKE ?'''
    cursor.execute(query, (f"%{search_title}%",))
    movies = cursor.fetchall()
    return convert_to_json(cursor, movies)        

def update_movie(connection, movie_id, movie):
    cursor = connection.cursor()
    query='''
        UPDATE Movies
        SET
            title = COALESCE(?, title),
            genre = COALESCE(?, genre),
            release_year = COALESCE(?, release_year),
            director = COALESCE(?, director),
            rating = COALESCE(?, rating),
            description = COALESCE(?, description),
            poster = COALESCE(?, poster),
            price = COALESCE(?, price)
        WHERE id = ?
    '''
    cursor.execute(query, 
                   (movie.get('title'), 
                    movie.get('genre'), 
                    movie.get('release_year'),
                    movie.get('director'),
                    movie.get('rating'),
                    movie.get('description'),
                    movie.get('poster'),
                    movie.get('price'),
                    movie_id,))
    connection.commit()
    return cursor.rowcount