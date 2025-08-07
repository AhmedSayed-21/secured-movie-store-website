from flask import Flask, jsonify, render_template, request, redirect, url_for,session,flash
from markupsafe import  Markup, escape
import os
import validators
import database as db
import utils

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads/'
# app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
connection = db.connect_to_database()
app.secret_key = "SUPER-SECRET"
# limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["50 per minute"], storage_uri="memory://")
app.config['SESSION_COOKIE_HTTPONLY'] = False

#------------------------------ Purchase Controler --------------------------------#
@app.route('/add_to_cart')
def add_to_cart():
    movie_id = request.args.get('movie_id')
    movie_title = request.args.get('movie_title')
    price = request.args.get('price')

    # Check if user is logged in
    if 'username' not in session:
        flash("You must be logged in to add items to your cart.", "warning")
        return redirect(url_for('login'))

    if not movie_id or not price:
        flash("Invalid product or price.", "danger")
        return redirect(url_for('index'))

    # Store cart information in the session
    cart = session.get('cart', [])
    cart.append({'movie_id': movie_id, 'movie_title': movie_title, 'price': price, 'quantity': 1})
    session['cart'] = cart

    flash(f"Added product {movie_id} with price {price} to your cart.", "success")
    return redirect(url_for('index'))

@app.route('/cart')
def cart():
    cart = session.get('cart', [])
    return render_template('cart.html', cart=cart)

@app.route('/checkout')
def checkout():
    movie_id = request.args.get('movie_id')
    name = request.args.get('name')
    price = request.args.get('price')

    movies = db.get_all_movies(connection)
    real_price = utils.get_movie_by_id(movies, movie_id).get('price')
    session['Correct_MAC'] = utils.create_mac(real_price)
    
    return render_template('checkout.html', movie_id=movie_id, name=name, price=price)

@app.route('/confirm_purchase', methods=['POST'])
def confirm_purchase():
    price = request.form['price']
    Possible_Correct_MAC = utils.create_mac(price)

    if 'Correct_MAC' in session and session['Correct_MAC'] == Possible_Correct_MAC:
        return f"Purchase confirmed at price ${price}."
    else:
        return f"Purchase Failed, Please Try Again"

#------------------------------ Settings Controler --------------------------------#
@app.route('/setting', methods=['GET', 'POST',])
def setting():
    print(session)
    if 'username' in session:
        if request.method == 'GET':
            username = request.args.get('username', session['username'])
            if username != session['username'] and username != 'admin':
                return f"unauthorized"
            data = db.get_user(connection, username)
            return render_template('setting.html', data=data)
        
        elif request.method == 'POST':
            form_type = request.form.get('form_name')
            username = request.args.get('username', session['username'])
            if username != session['username'] and username != 'admin':
                return 'unauthorized'
            
            if form_type == 'create_movie':
                photo = request.files.get('poster')
                if photo:
                    if not validators.allowed_file_size(photo):
                        return f"Unallowed size."
                    elif not validators.allowed_file(photo.filename):
                        return f"Unallowed extention."
                    else:
                        if not os.path.exists(app.config['UPLOAD_FOLDER']):
                            os.makedirs(app.config['UPLOAD_FOLDER'])
                        poster_path = os.path.join(app.config['UPLOAD_FOLDER'], photo.filename)
                        photo.save(poster_path)
                        flash('Movie successfully added with poster')

                        db.add_movie(connection,
                                     request.form.get('title'),
                                     request.form.get('genre'),
                                     request.form.get('release_year'),
                                     request.form.get('director'),
                                     request.form.get('rating'),
                                     request.form.get('description'),
                                     photo.filename,
                                     request.form.get('price'))
            
            return redirect(url_for('index'))
    else:
        return redirect(url_for('login'))


#------------------------------ Users Controler --------------------------------#
@app.route('/')
def index():
    movies = db.get_all_movies(connection)
    print(movies)
    return render_template('index.html', m=movies)

@app.route('/register', methods=['GET', 'POST'])
# @limiter.limit("10 per minute")
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if not utils.is_strong_password(password):
            flash("Sorry You Entered a weak Password Please Choose a stronger one", "danger")
            return render_template('register.html')

        user = db.get_user(connection, username)
        if user:
            flash("Username already exists. Please choose a different username.", "danger")
            return render_template('register.html')
        else:
            db.add_user(connection, username, password)
            return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
# @limiter.limit("10 per minute")
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = db.get_user(connection, username)

        if user:
            if utils.is_password_match(password, user[2]):
                session['username'] = user[1]
                session['user_id'] = user[0]
                return redirect(url_for('index'))
            else:
                flash("Invalid username or password", "danger")
                return render_template('login.html')

        else:
            flash("Invalid username or password", "danger")
            return render_template('login.html')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))

#------------------------------ Movies Controler --------------------------------#
# INDEX: Get all movies 
@app.route('/movies', methods=['GET'])
def get_all_movies():
    movies = db.get_all_movies(connection)
    return jsonify(movies)

# CREATE: Add a new movie
@app.route('/movies', methods=['POST'])
def create_movie():
    data = escape(request.json)
    if not all([data['title'], data['genre']]):
        return jsonify({"error": "Title and genre are required"}), 400
    
    db.add_movie(connection, 
                 data['title'], 
                 data['genre'],
                 data['release_year'], 
                 data['director'],
                 data['rating'],
                 data['description'],
                 data['poster'],
                 data['price'])
    
    return jsonify({"message": "Movie added successfully"}), 201

# READ: Get a specific movie by ID
@app.route('/movies/<int:id>', methods=['GET'])
def get_movie(id):
    movie = db.get_movie_details(connection, id)
    if movie:
        return jsonify(movie), 200
    else:
        return jsonify({"error": "Movie not found"}), 404    

# UPDATE: Update an existing movie
@app.route('/movies/<int:id>', methods=['PATCH'])
def update_movie(id):
    data = escape(request.json)
    row_count = db.update_movie(connection, id, data)
    if row_count > 0:
        return jsonify({"message": "Movie updated successfully"}), 201
    else:
        return jsonify({"error": "Movie not found"}), 404


# DELETE: Delete a movie
@app.route('/movies/<int:id>', methods=['DELETE'])
def delete_movie(id):    
    rowcount = db.delete_movie(connection, id)
    if rowcount > 0:
        return jsonify({"message": "Movie deleted successfully"}), 200
    else:
        return jsonify({"error": "Movie not found"}), 404

@app.route('/movies/search', methods=['POST'])
def search_movie_by_title():
    search_query = escape(request.json.get('search_query'))
    movies_title = db.search_movies(connection, search_query)
    print(movies_title)
    return movies_title


if __name__ == '__main__':
    db.init_movies_table(connection)
    db.init_users_table(connection)
    db.seed_admin_user(connection)
    app.run(debug=True)