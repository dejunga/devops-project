from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import InputRequired
from datetime import datetime
from os import environ
import time
from sqlalchemy.exc import OperationalError

app = Flask(__name__)
# Configure secret key for flask - used for session sharing
app.config['SECRET_KEY'] = 'your-secret-key'

# Configure database connection from environment.
db_user = environ.get('DB_USER')
db_pass = environ.get('DB_PASS')
db_host = environ.get('DB_HOST')
db_name = environ.get('DB_NAME')
db_port = environ.get('DB_PORT', '3306')

if db_host and db_user and db_pass and db_name:
    app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}'
else:
    # Fallback for local runs and tests with no MySQL server configured.
    app.config['SQLALCHEMY_DATABASE_URI'] = environ.get('DATABASE_URL', 'sqlite:///tempconverter.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

student = environ.get('STUDENT', 'Default Student')
college = environ.get('COLLEGE', 'Default College')

db = SQLAlchemy(app)

class Temperature(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    celsius = db.Column(db.Float, nullable=False)
    fahrenheit = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    ip_address = db.Column(db.String(20), nullable=False)
    user_agent = db.Column(db.String(200), nullable=False)

with app.app_context():
    # Robust startup: the DB container may not be ready yet, and with multiple
    # gunicorn workers / app replicas several processes may call create_all at
    # once. Retry while the DB is unreachable; tolerate "table already exists"
    # (MySQL error 1050) from a concurrent creator.
    for attempt in range(30):
        try:
            db.create_all()
            break
        except OperationalError as exc:
            code = exc.orig.args[0] if exc.orig and exc.orig.args else None
            if code == 1050:  # table already created by another process
                break
            time.sleep(2)  # DB not ready yet, wait and retry
    else:
        raise RuntimeError('Database not reachable after retries')

def celsius_to_fahrenheit(celsius):
    """Convert Celsius to Fahrenheit, rounded to 2 decimals."""
    return round((celsius * 1.8) + 32, 2)

class TemperatureForm(FlaskForm):
    celsius = StringField('Celsius', validators=[InputRequired()])
    submit = SubmitField('Convert')

@app.route('/', methods=['GET', 'POST'])
def index():
    form = TemperatureForm()
    if form.validate_on_submit():
        celsius = float(form.celsius.data)
        fahrenheit = celsius_to_fahrenheit(celsius)
        temperature = Temperature(celsius=celsius, fahrenheit=fahrenheit, ip_address=request.remote_addr, user_agent=request.user_agent.string)
        db.session.add(temperature)
        db.session.commit()
    temperatures = Temperature.query.order_by(Temperature.date.desc()).limit(10).all()
    # log_entries = [(t.fahrenheit, t.ip_address, t.user_agent.split()[0], t.date.strftime('%m/%d/%Y %I:%M:%S %p')) for t in temperatures]
    log_entries = [(t.date.strftime('%m/%d/%Y %I:%M:%S %p'), t.celsius, t.fahrenheit, t.ip_address, t.user_agent.split()[0], ) for t in temperatures]
    return render_template('index.html', form=form, log_entries=log_entries, student=student, college=college)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
