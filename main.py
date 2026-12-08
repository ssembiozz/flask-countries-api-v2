import hashlib
import re
import sqlite3
import os
from contextlib import closing
from uuid import uuid4
from flask import Flask, request, jsonify, redirect
from flask_restx import Api, Resource, fields

VERIFY_TOKEN = 'TUSUR-YATSYNA-20261110-96089583'
app = Flask(__name__)
app.config['DB_PATH'] = os.environ.get('DB_PATH', 'countries.sqlite3')
api = Api(app, title='Страны: язык и население API', version='2.0', doc='/swagger/')
ns = api.namespace('countries', path='/api/countries')
vs = api.namespace('verification', path='/api/disease')

country_fields = {'name': fields.String(required=True), 'capital': fields.String(required=True), 'language': fields.String(required=True), 'population': fields.Integer(required=True, min=0), 'area': fields.Float(required=True, min=0), 'continent': fields.String(required=True), 'gdp': fields.Float(required=True, min=0)}
country_model = api.model('CountryInput', country_fields)
verify_model = api.model('VerificationInput', {'country': fields.String(required=True), 'disease': fields.String(required=True), 'date': fields.String(required=True), 'sick': fields.Integer(required=True, min=0), 'recovered': fields.Integer(required=True, min=0), 'deaths': fields.Integer(required=True, min=0)})
seed = [('1','Россия','Москва','Русский',146000000,17125191,'Европа/Азия',1770),('2','Китай','Пекин','Китайский',1412000000,9596961,'Азия',17700),('3','США','Вашингтон','Английский',331000000,9833517,'Северная Америка',25400),('4','Франция','Париж','Французский',68000000,551695,'Европа',2780)]

def db():
    conn = sqlite3.connect(app.config['DB_PATH'], timeout=15)
    conn.row_factory = sqlite3.Row
    with conn:
        conn.execute('CREATE TABLE IF NOT EXISTS countries (id TEXT PRIMARY KEY, name TEXT, capital TEXT, language TEXT, population INTEGER, area REAL, continent TEXT, gdp REAL, deleted INTEGER DEFAULT 0)')
        conn.execute('CREATE TABLE IF NOT EXISTS verification (id TEXT PRIMARY KEY, country TEXT, disease TEXT, date TEXT, sick INTEGER, recovered INTEGER, deaths INTEGER)')
        conn.execute('CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY)')
        if conn.execute("INSERT OR IGNORE INTO metadata VALUES ('seeded')").rowcount:
            conn.executemany('INSERT INTO countries VALUES (?,?,?,?,?,?,?,?,0)', seed)
    return conn

def public(row):
    return {k: row[k] for k in row.keys() if k != 'deleted'}

def normalize_text(text):
    return '\n'.join(re.sub(r'\s+', ' ', line.strip()) for line in text.split('\n') if line.strip())

@app.after_request
def add_verify_hash(response):
    if request.method == 'GET' and re.fullmatch(r'/api/disease(?:/[^/]+)?/?', request.path) and response.status_code == 200:
        response.headers['X-Verify-Hash'] = hashlib.sha256(normalize_text(response.get_data(as_text=True)).encode('utf-8')).hexdigest()
    return response

@app.get('/')
def home():
    return redirect('/swagger/')

@ns.route('/', strict_slashes=False)
class Countries(Resource):
    @ns.doc(params={'sort_by':'Поле сортировки', 'order':'asc или desc'})
    def get(self):
        field = request.args.get('sort_by', 'id')
        order = request.args.get('order', 'asc')
        if field not in ['id', *country_fields] or order not in ('asc','desc'):
            ns.abort(400, 'Invalid sorting parameters')
        with closing(db()) as conn:
            return [public(r) for r in conn.execute(f'SELECT * FROM countries WHERE deleted=0 ORDER BY {field} {order}')]
    @ns.expect(country_model, validate=True)
    def post(self):
        data = {k: request.json[k] for k in country_fields}
        ident = uuid4().hex[:12]
        with closing(db()) as conn, conn:
            conn.execute('INSERT INTO countries VALUES (?,?,?,?,?,?,?,?,0)', (ident, *data.values()))
        return {'id':ident, **data}, 201

@ns.route('/<string:id>')
class Country(Resource):
    def get(self, id):
        with closing(db()) as conn:
            row = conn.execute('SELECT * FROM countries WHERE id=? AND deleted=0', (id,)).fetchone()
            if row is None: ns.abort(404, 'Country not found')
            return public(row)
    @ns.expect(country_model, validate=True)
    def put(self, id):
        data = {k: request.json[k] for k in country_fields}
        with closing(db()) as conn, conn:
            if not conn.execute('UPDATE countries SET name=?,capital=?,language=?,population=?,area=?,continent=?,gdp=? WHERE id=? AND deleted=0', (*data.values(), id)).rowcount:
                ns.abort(404, 'Country not found')
        return {'id':id, **data}
    @ns.doc(params={'confirm':'Введите true для подтверждения удаления'})
    @ns.response(204, 'Soft deleted')
    def delete(self, id):
        if request.args.get('confirm') != 'true': ns.abort(400, 'Confirmation required: confirm=true')
        with closing(db()) as conn, conn:
            if not conn.execute('UPDATE countries SET deleted=1 WHERE id=? AND deleted=0', (id,)).rowcount:
                ns.abort(404, 'Country not found')
        return '', 204

@ns.route('/statistics/<string:field>')
class Statistics(Resource):
    def get(self, field):
        if field not in ('population','area','gdp'): ns.abort(400, 'Invalid numeric field')
        with closing(db()) as conn:
            row = conn.execute(f'SELECT min({field}) AS min,max({field}) AS max,avg({field}) AS avg,count(*) AS count FROM countries WHERE deleted=0').fetchone()
            return {'field':field, **dict(row)}

@vs.route('/', strict_slashes=False)
class VerificationList(Resource):
    @vs.expect(verify_model, validate=True)
    def post(self):
        data = {k:request.json[k] for k in verify_model.keys()}
        if data['disease'] != VERIFY_TOKEN or data['country'] != 'Verification': vs.abort(400, 'Invalid verification token or country')
        ident = uuid4().hex[:12]
        with closing(db()) as conn, conn:
            conn.execute('INSERT INTO verification VALUES (?,?,?,?,?,?,?)', (ident,*data.values()))
        return {'id':ident, **data}, 201
    def get(self):
        with closing(db()) as conn:
            return [dict(r) for r in conn.execute('SELECT * FROM verification ORDER BY rowid')]

@vs.route('/<string:id>')
class VerificationItem(Resource):
    def get(self, id):
        with closing(db()) as conn:
            row = conn.execute('SELECT * FROM verification WHERE id=?', (id,)).fetchone()
            if row is None: vs.abort(404, 'Record not found')
            return dict(row)

if __name__ == '__main__':
    app.run()
