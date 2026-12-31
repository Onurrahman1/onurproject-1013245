from datetime import date
from functools import wraps
from flask import redirect, session, url_for

STATUSES = ('Applied', 'Interview', 'Offer', 'Rejected')

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped

def validate_application(form):
    company = form.get('company', '').strip()
    title = form.get('job_title', '').strip()
    if not company or not title:
        return 'Company and job title are required.'
    if len(company) > 100 or len(title) > 100 or len(form.get('notes', '')) > 2000:
        return 'One of the fields is too long.'
    if form.get('status') not in STATUSES:
        return 'Choose a valid status.'
    try:
        date.fromisoformat(form.get('applied_date', ''))
    except ValueError:
        return 'Enter a valid application date.'
    return None

def linear_search(applications, query):
    # Visit each application once and keep matching companies or titles.
    query = query.strip().lower()
    matches = []
    for item in applications:
        if query in item['company'].lower() or query in item['job_title'].lower():
            matches.append(item)
    return matches

def sort_applications(applications):
    # Insertion sort: newest application date first, then newest id.
    result = list(applications)
    for i in range(1, len(result)):
        current = result[i]
        key = (current['applied_date'], current['id'])
        j = i - 1
        while j >= 0 and (result[j]['applied_date'], result[j]['id']) < key:
            result[j + 1] = result[j]
            j -= 1
        result[j + 1] = current
    return result
