# QATrack+ Installation Guide

QATrack+ is a fully configurable, free, and open source (MIT License) web application for managing QA data for radiation therapy and medical imaging equipment.

## Prerequisites

- Python 3.8+ (tested with Python 3.13)
- PostgreSQL 12+ (or MySQL/MariaDB)
- Git
- Node.js and npm (for frontend assets)
- Redis (for Celery task queue)

## Installation Steps

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/qatrackplus.git
cd qatrackplus
```

### 2. Set Up Python Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Python Dependencies

```bash
cd qatrackplus
pip install -r requirements/base.txt
```

### 4. Database Setup

#### PostgreSQL Setup
```bash
# Create database and user
sudo -u postgres psql
CREATE DATABASE qatrackplus;
CREATE USER qatrack WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE qatrackplus TO qatrack;
\q
```

### 5. Configure Local Settings

```bash
# Copy the example configuration file
cp qatrack/local_settings.py.example qatrack/local_settings.py

# Edit local_settings.py with your database credentials and other settings
# nano qatrack/local_settings.py
```

Key settings to configure:
- `DATABASES` - Database connection details
- `ALLOWED_HOSTS` - Your server's IP/domain
- `SECRET_KEY` - Generate a new secret key for production
- `TIME_ZONE` - Your local timezone
- Email settings if you want notifications

### 6. Initialize Database

```bash
python manage.py migrate
python manage.py createsuperuser  # Create admin account
```

### 7. Collect Static Files

```bash
python manage.py collectstatic
```

### 8. Load Initial Data (Optional)

```bash
# If you have fixture files
python manage.py loaddata fixtures/initial_data.json
```

### 9. Run Development Server

```bash
python manage.py runserver 0.0.0.0:8000
```

Access QATrack+ at http://localhost:8000

## Production Deployment

For production deployment, use:
- Gunicorn or uWSGI as WSGI server
- Nginx or Apache as reverse proxy
- Supervisor or systemd for process management
- Redis for Celery background tasks

### Example Gunicorn Setup

```bash
pip install gunicorn
gunicorn qatrack.wsgi:application --bind 0.0.0.0:8000
```

### Celery Setup (for background tasks)

```bash
# Install Redis
sudo apt-get install redis-server  # Ubuntu/Debian

# Start Celery worker
celery -A qatrack worker -l info

# Start Celery beat (for scheduled tasks)
celery -A qatrack beat -l info
```

## Environment Variables

You can use environment variables instead of hardcoding sensitive data:

```bash
export QATRACK_DB_NAME="qatrackplus"
export QATRACK_DB_USER="qatrack"
export QATRACK_DB_PASSWORD="your_password"
export QATRACK_SECRET_KEY="your_secret_key"
```

## Troubleshooting

### Common Issues

1. **Database connection errors**: Check your database credentials in `local_settings.py`
2. **Static files not loading**: Run `python manage.py collectstatic`
3. **Permission errors**: Ensure the application has write access to media/ and logs/ directories
4. **Import errors**: Make sure all dependencies are installed with `pip install -r requirements/base.txt`

## Documentation

- Full documentation: http://docs.qatrackplus.com
- Release notes: https://docs.qatrackplus.com/en/stable/release_notes.html
- Support: https://github.com/qatrackplus/qatrackplus/issues

## License

QATrack+ is distributed under the MIT License. See LICENSE file for details.

## Security Notes

- Always change the default `SECRET_KEY` in production
- Use strong passwords for database and admin accounts
- Keep DEBUG = False in production
- Configure HTTPS for production deployments
- Regularly update dependencies for security patches