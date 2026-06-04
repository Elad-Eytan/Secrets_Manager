"""
Application entry point
"""
import os
from app import create_app, db

# Create Flask application
app = create_app(os.environ.get('FLASK_ENV', 'development'))


@app.shell_context_processor
def make_shell_context():
    """Make shell context for flask shell command"""
    return {'db': db}


if __name__ == '__main__':
    # Run the Flask development server
    debug_mode = os.environ.get('FLASK_DEBUG', True)
    app.run(debug=debug_mode, host='127.0.0.1', port=5000)
