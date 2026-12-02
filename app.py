import os
from datetime import datetime, date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'CHANGE-ME-BEFORE-DEPLOYMENT')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///filex.db').replace('postgres://','postgresql://')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Office(db.Model):
    id=db.Column(db.Integer, primary_key=True); name=db.Column(db.String(120), nullable=False); created_at=db.Column(db.DateTime, default=datetime.utcnow)
class User(db.Model):
    id=db.Column(db.Integer, primary_key=True); office_id=db.Column(db.Integer, db.ForeignKey('office.id'), nullable=False); name=db.Column(db.String(100), nullable=False); username=db.Column(db.String(80), unique=True, nullable=False); password_hash=db.Column(db.String(255), nullable=False); role=db.Column(db.String(20), default='agent'); active=db.Column(db.Boolean, default=True)
class Property(db.Model):
    id=db.Column(db.Integer, primary_key=True); office_id=db.Column(db.Integer, db.ForeignKey('office.id'), nullable=False); created_by=db.Column(db.Integer, db.ForeignKey('user.id')); code=db.Column(db.String(30)); kind=db.Column(db.String(40)); deal_type=db.Column(db.String(20), default='فروش'); city=db.Column(db.String(80)); area=db.Column(db.Float); land_area=db.Column(db.Float); rooms=db.Column(db.Integer); price=db.Column(db.Integer); price_per_meter=db.Column(db.Integer); deed=db.Column(db.String(80)); address=db.Column(db.String(250)); description=db.Column(db.Text); status=db.Column(db.String(30), default='فعال'); created_at=db.Column(db.DateTime, default=datetime.utcnow)
class Customer(db.Model):
    id=db.Column(db.Integer, primary_key=True); office_id=db.Column(db.Integer, db.ForeignKey('office.id'), nullable=False); assigned_to=db.Column(db.Integer, db.ForeignKey('user.id')); name=db.Column(db.String(100), nullable=False); phone=db.Column(db.String(30)); customer_type=db.Column(db.String(30), default='خریدار'); budget_min=db.Column(db.Integer); budget_max=db.Column(db.Integer); desired_kind=db.Column(db.String(50)); desired_city=db.Column(db.String(80)); notes=db.Column(db.Text); created_at=db.Column(db.DateTime, default=datetime.utcnow)
class Followup(db.Model):
    id=db.Column(db.Integer, primary_key=True); office_id=db.Column(db.Integer, db.ForeignKey('office.id'), nullable=False); customer_id=db.Column(db.Integer, db.ForeignKey('customer.id')); user_id=db.Column(db.Integer, db.ForeignKey('user.id')); due_at=db.Column(db.DateTime, nullable=False); note=db.Column(db.String(300)); status=db.Column(db.String(20), default='باز'); created_at=db.Column(db.DateTime, default=datetime.utcnow)
class Deal(db.Model):
    id=db.Column(db.Integer, primary_key=True); office_id=db.Column(db.Integer, db.ForeignKey('office.id'), nullable=False); property_id=db.Column(db.Integer, db.ForeignKey('property.id')); customer_id=db.Column(db.Integer, db.ForeignKey('customer.id')); amount=db.Column(db.Integer, default=0); commission_total=db.Column(db.Integer, default=0); office_share=db.Column(db.Integer, default=0); agent_share=db.Column(db.Integer, default=0); status=db.Column(db.String(30), default='مذاکره'); notes=db.Column(db.Text); created_at=db.Column(db.DateTime, default=datetime.utcnow)

def current_user(): return db.session.get(User, session.get('uid')) if session.get('uid') else None
def login_required(fn):
 @wraps(fn)
 def wrapper(*a,**kw):
  if not current_user(): return redirect(url_for('login'))
  return fn(*a,**kw)
 return wrapper
def admin_required(fn):
 @wraps(fn)
 def wrapper(*a,**kw):
  u=current_user()
  if not u: return redirect(url_for('login'))
  if u.role not in ('owner','admin'): flash('دسترسی مدیر لازم است.'); return redirect(url_for('dashboard'))
  return fn(*a,**kw)
 return wrapper
@app.context_processor
def inject(): return {'me':current_user(), 'today':date.today()}
@app.route('/setup', methods=['GET','POST'])
def setup():
 if User.query.first(): return 'راه‌اندازی قبلاً انجام شده است.', 403
 if request.method=='POST':
  office=Office(name=request.form['office']); db.session.add(office); db.session.flush()
  u=User(office_id=office.id,name=request.form['name'],username=request.form['username'],password_hash=generate_password_hash(request.form['password']),role='owner'); db.session.add(u); db.session.commit(); session['uid']=u.id; return redirect(url_for('dashboard'))
 return render_template('setup.html')
@app.route('/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  u=User.query.filter_by(username=request.form['username'],active=True).first()
  if u and check_password_hash(u.password_hash,request.form['password']): session.clear(); session['uid']=u.id; return redirect(url_for('dashboard'))
  flash('نام کاربری یا رمز عبور اشتباه است.')
 return render_template('login.html')
@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('login'))
@app.route('/')
@login_required
def dashboard():
 u=current_user(); oid=u.office_id
 return render_template('dashboard.html', props=Property.query.filter_by(office_id=oid).count(), customers=Customer.query.filter_by(office_id=oid).count(), deals=Deal.query.filter_by(office_id=oid).count(), followups=Followup.query.filter_by(office_id=oid,status='باز').count(), due=Followup.query.filter_by(office_id=oid,status='باز').order_by(Followup.due_at).limit(8).all())
@app.route('/properties',methods=['GET','POST'])
@login_required
def properties():
 u=current_user()
 if request.method=='POST':
  p=Property(office_id=u.office_id,created_by=u.id,code=request.form.get('code'),kind=request.form.get('kind'),deal_type=request.form.get('deal_type'),city=request.form.get('city'),area=flt('area'),land_area=flt('land_area'),rooms=integer('rooms'),price=integer('price'),price_per_meter=integer('price_per_meter'),deed=request.form.get('deed'),address=request.form.get('address'),description=request.form.get('description'))
  db.session.add(p); db.session.commit(); flash('فایل با موفقیت ثبت شد.'); return redirect(url_for('properties'))
 q=request.args.get('q',''); query=Property.query.filter_by(office_id=u.office_id)
 if q: query=query.filter(db.or_(Property.city.contains(q),Property.kind.contains(q),Property.code.contains(q)))
 return render_template('properties.html',items=query.order_by(Property.created_at.desc()).all())
def flt(k):
 try:return float(request.form.get(k) or 0)
 except:return 0
def integer(k):
 try:return int(request.form.get(k) or 0)
 except:return 0
@app.route('/customers',methods=['GET','POST'])
@login_required
def customers():
 u=current_user()
 if request.method=='POST':
  c=Customer(office_id=u.office_id,assigned_to=u.id,name=request.form['name'],phone=request.form.get('phone'),customer_type=request.form.get('customer_type'),budget_min=integer('budget_min'),budget_max=integer('budget_max'),desired_kind=request.form.get('desired_kind'),desired_city=request.form.get('desired_city'),notes=request.form.get('notes')); db.session.add(c); db.session.commit(); flash('مشتری ثبت شد.'); return redirect(url_for('customers'))
 q=request.args.get('q',''); query=Customer.query.filter_by(office_id=u.office_id)
 if q: query=query.filter(db.or_(Customer.name.contains(q),Customer.phone.contains(q)))
 return render_template('customers.html',items=query.order_by(Customer.created_at.desc()).all())
@app.route('/followups',methods=['GET','POST'])
@login_required
def followups():
 u=current_user()
 if request.method=='POST':
  due=datetime.strptime(request.form['due_at'],'%Y-%m-%dT%H:%M'); f=Followup(office_id=u.office_id,customer_id=integer('customer_id') or None,user_id=u.id,due_at=due,note=request.form.get('note')); db.session.add(f); db.session.commit(); flash('یادآوری ثبت شد.'); return redirect(url_for('followups'))
 return render_template('followups.html',items=Followup.query.filter_by(office_id=u.office_id).order_by(Followup.due_at).all(), customers=Customer.query.filter_by(office_id=u.office_id).all())
@app.post('/followups/<int:id>/done')
@login_required
def done(id):
 f=Followup.query.filter_by(id=id,office_id=current_user().office_id).first_or_404(); f.status='انجام‌شده'; db.session.commit(); return redirect(url_for('followups'))
@app.route('/deals',methods=['GET','POST'])
@login_required
def deals():
 u=current_user()
 if request.method=='POST':
  total=integer('commission_total'); office=integer('office_share'); d=Deal(office_id=u.office_id,property_id=integer('property_id') or None,customer_id=integer('customer_id') or None,amount=integer('amount'),commission_total=total,office_share=office,agent_share=total-office,status=request.form.get('status'),notes=request.form.get('notes')); db.session.add(d); db.session.commit(); flash('پرونده معامله ثبت شد.'); return redirect(url_for('deals'))
 return render_template('deals.html',items=Deal.query.filter_by(office_id=u.office_id).order_by(Deal.created_at.desc()).all(),props=Property.query.filter_by(office_id=u.office_id).all(),customers=Customer.query.filter_by(office_id=u.office_id).all())
@app.route('/team',methods=['GET','POST'])
@admin_required
def team():
 u=current_user()
 if request.method=='POST':
  if User.query.filter_by(username=request.form['username']).first(): flash('این نام کاربری قبلاً استفاده شده است.')
  else: db.session.add(User(office_id=u.office_id,name=request.form['name'],username=request.form['username'],password_hash=generate_password_hash(request.form['password']),role=request.form['role'])); db.session.commit(); flash('کاربر جدید اضافه شد.')
 return render_template('team.html',items=User.query.filter_by(office_id=u.office_id).all())
@app.route('/manifest.webmanifest')
def manifest(): return jsonify({'name':'FILEX CRM','short_name':'FILEX','start_url':'/','display':'standalone','background_color':'#f4f6fa','theme_color':'#10243a','icons':[]})
@app.route('/sw.js')
def sw(): return app.send_static_file('sw.js')
with app.app_context(): db.create_all()
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT',5000)),debug=False)
