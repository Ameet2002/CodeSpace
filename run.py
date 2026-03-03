"""Entry point used by development or production deployment."""

from app import create_app

app = create_app()

if __name__ == '__main__':
    # ensure tables exist (create_app already did this)
    app.run(host='0.0.0.0', port=5000)
