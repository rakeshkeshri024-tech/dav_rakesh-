from flask import Flask, render_template, request, jsonify, json, url_for
import requests
import os
import time
from urllib.parse import urlparse # <- इसे जोड़ें
from duckduckgo_search import DDGS # <- इसे जोड़ें (और googlesearch वाली लाइन हटा दें)

app = Flask(__name__)

# --- API Keys ---
WEATHER_API_KEY = "0584039e1281ce4986015a2ad3492f68"
NEWS_API_KEY = "f2abee7bcc5540b398d96a4cbd50984f"

# This is our mini-database for local search
SEARCHABLE_DATA = [
    {
        'type': 'web',
        'title': 'Flask - Web Development, One Drop at a Time',
        'link': 'https://flask.palletsprojects.com/',
        'formattedUrl': 'flask.palletsprojects.com',
        'snippet': 'Flask is a micro web framework written in Python that lets you develop web applications. This project is built using Flask.'
    },
    {
        'type': 'web',
        'title': 'Python Official Website',
        'link': 'https://www.python.org/',
        'formattedUrl': 'python.org',
        'snippet': 'The official home of the Python Programming Language. The backend of this site is in Python.'
    }
]

# --- Homepage par dikhane ke liye lists ---
TRENDING_TOPICS = ["Flask", "Python", "CodeSandbox", "Cat"]
FAVORITE_LINKS = [
    {'name': 'GitHub', 'url': 'https://github.com'},
    {'name': 'Google Drive', 'url': 'https://drive.google.com'},
    {'name': 'CodePen', 'url': 'https://codepen.io'}
]


@app.route('/')
def home():
    """Renders the homepage and passes trends and favorites."""
    return render_template('index.html', trends=TRENDING_TOPICS, favorites=FAVORITE_LINKS)

@app.route('/weather')
def get_weather():
    # ... (This function remains the same)
    city = request.args.get('city', 'Bhagalpur')
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
    try:
        response = requests.get(url)
        response.raise_for_status()
        weather_data = response.json()
        data_to_send = {
            'temp': round(weather_data['main']['temp']),
            'description': weather_data['weather'][0]['description'].title(),
            'icon': weather_data['weather'][0]['icon']
        }
        return jsonify(data_to_send)
    except requests.exceptions.RequestException as e:
        print(f"Weather API Error: {e}")
        return jsonify({'error': 'Could not fetch weather data'}), 500

@app.route('/news')
def get_news():
    # ... (This function remains the same)
    url = f"https://newsapi.org/v2/top-headlines?country=in&pageSize=4&apiKey={NEWS_API_KEY}"
    try:
        response = requests.get(url)
        response.raise_for_status()
        news_data = response.json().get('articles', [])
        return jsonify(news_data)
    except requests.exceptions.RequestException as e:
        print(f"News API Error: {e}")
        return jsonify({'error': 'Could not fetch news data'}), 500

import time # Upar import section mein 'import time' jod dein

# ... (baaki code waisa hi rahega)

@app.route('/search')
def search():
    """
    Handles web search using a stabilized and reliable DuckDuckGo Search API call.
    """
    query = request.args.get('q', '').strip() # strip() function se faltu space hat jayenge
    search_type = request.args.get('type', 'web')
    page = int(request.args.get('page', 1))
    results_per_page = 10

    start_time = time.time()
    found_results = []
    
    # Agar search box khali hai to aage kuch na karein
    if not query or search_type != 'web':
        return render_template(
            'results.html',
            query=query, results=[], search_type=search_type,
            response_time=round(time.time() - start_time, 2)
        )

    try:
        # STABLE METHOD: Ek baar mein 25 results fetch karein, isse API call stable rahegi.
        # Timeout add kiya hai taki app hang na ho.
        all_ddgs_results = []
        with DDGS(timeout=10) as ddgs:
            # ddgs.text ek generator hai, ise list mein badalna zaroori hai
            ddgs_generator = ddgs.text(query, region='in-en', max_results=25)
            all_ddgs_results = list(ddgs_generator)

        # Ab jo results mile hain, unhe manually pages mein baantein
        start_index = (page - 1) * results_per_page
        end_index = start_index + results_per_page
        
        paginated_list = all_ddgs_results[start_index:end_index]

        for result in paginated_list:
            found_results.append({
                'link': result['href'],
                'title': result['title'],
                'snippet': result.get('body', 'Is result ke liye snippet uplabdh nahi hai.'),
                'formattedUrl': urlparse(result['href']).netloc
            })

    except Exception as e:
        # Agar koi bhi error aata hai to woh aapke terminal mein dikhega
        print(f"--- SEARCH ENGINE MEIN ERROR AAYA ---")
        print(f"Search Query: '{query}', Page Number: {page}")
        print(f"Error Details: {e}")
        print(f"------------------------------------")
        
    response_time = round(time.time() - start_time, 2)

    # Behtar pagination logic
    has_next_page = len(all_ddgs_results) > end_index
    next_page_url = url_for('search', q=query, type=search_type, page=page + 1) if has_next_page else None
    prev_page_url = url_for('search', q=query, type=search_type, page=page - 1) if page > 1 else None

    return render_template(
        'results.html',
        query=query,
        results=found_results,
        results_count=len(found_results),
        search_type=search_type,
        response_time=response_time,
        prev_page_url=prev_page_url,
        next_page_url=next_page_url
    )
# ... (baaki code waisa hi rahega)
# --- To-Do List ke liye Naye Functions aur Routes ---

def load_todos():
    """todos.json file se to-do items load karta hai."""
    if not os.path.exists('todos.json'):
        return []
    with open('todos.json', 'r') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_todos(todos):
    """To-do items ko todos.json file mein save karta hai."""
    with open('todos.json', 'w') as f:
        json.dump(todos, f, indent=4)

@app.route('/get_todos')
def get_todos():
    """Sabhi to-do items ko bhejta hai."""
    todos = load_todos()
    return jsonify(todos)

@app.route('/add_todo', methods=['POST'])
def add_todo():
    """Ek naya to-do item jodta hai."""
    new_todo_text = request.json.get('text')
    if not new_todo_text:
        return jsonify({'error': 'Todo text is required'}), 400
    
    todos = load_todos()
    todos.append({'text': new_todo_text, 'done': False})
    save_todos(todos)
    return jsonify({'success': True})

@app.route('/toggle_todo', methods=['POST'])
def toggle_todo():
    """Kisi to-do item ko complete ya incomplete mark karta hai."""
    todo_index = request.json.get('index')
    todos = load_todos()
    if 0 <= todo_index < len(todos):
        todos[todo_index]['done'] = not todos[todo_index]['done']
        save_todos(todos)
        return jsonify({'success': True})
    return jsonify({'error': 'Invalid index'}), 400

@app.route('/delete_todo', methods=['POST'])
def delete_todo():
    """Kisi to-do item ko delete karta hai."""
    todo_index = request.json.get('index')
    todos = load_todos()
    if 0 <= todo_index < len(todos):
        todos.pop(todo_index)
        save_todos(todos)
        return jsonify({'success': True})
    return jsonify({'error': 'Invalid index'}), 400
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
    