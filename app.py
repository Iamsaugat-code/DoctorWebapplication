

from flask import Flask,jsonify,render_template,request,redirect,flash,url_for,session,Response
from email.message import EmailMessage
import os,random,time,smtplib
import mysql.connector
import base64
import re
import math
from decimal import Decimal
import sqlite3
from email.utils import make_msgid, formatdate
from datetime import datetime
from werkzeug.security import generate_password_hash,check_password_hash


app = Flask(__name__)
app.secret_key ="mykey123@andiamkingfromnepal"

DB = "doctor.db"

# create the table once when the app starts
con = sqlite3.connect(DB)
con.execute("PRAGMA foreign_keys = ON")

con.execute("""
            CREATE TABLE IF NOT EXISTS doctorlist (
            doctor_id INTEGER PRIMARY KEY AUTOINCREMENT,
            image longblob not null,
            imagetype varchar(20) not null,
            name varchar(90) not null,
            specalist varchar(170) not null,
            year INTEGER,
            rating REAL,
            fees REAL,
            status TEXT DEFAULT 'pending'
)
""")
# con.execute("drop table if exists doctorlist")


con.execute("""
            create table if not exists doctoravailability(
            id integer primary key AUTOINCREMENT,
            doctor_id int not null,
            doctor_name varchar(90),
            months varchar(25) not null,
            day_1 varchar(15) not null,
            day_2 varchar(15),
            day_3 varchar(15),
            from_time time,
            to_time time,
            foreign key (doctor_id) references doctorlist(doctor_id)
            )
          """) 

con.execute("""
           create table if not exists doctor_reason(
           id integer primary key AUTOINCREMENT,
           doctor_id int not null,
           doctor_name varchar(90) not null,
           reason varchar(300),
           foreign key(doctor_id) references doctorlist(doctor_id)
)
""")

con.execute("""
        create table if not exists book_appointment (
        book_id integer primary key AUTOINCREMENT,
        doctor_id int not null,
        doctor_name varchar(100) not null,
        specailist varchar(60) not null,
        fullname varchar(100) not null,
        address varchar(100) not null,
        phone varchar(10) not null check (length(phone) = 10 and phone not glob '*[^0-9]*'),
        gmail varchar(100) not null check (gmail like '_%@_%._%'),
        day_name varchar(25),
        appoint_time varchar(30) not null,
        booking_data date default (current_date),
        booking_time time default (current_time),
        image longblob,
        imagetype varchar(25),
        status varchar(15) default('pending'),
        username varchar(70) not null,
        views varchar(10) default('show'),
        foreign key(doctor_id) references doctorlist(doctor_id)
        )
""")

# con.execute("alter table useraccount rename to old_useraccount")

con.execute("""
       create table if not exists useraccount(
       user_id integer primary key AUTOINCREMENT,
       username varchar(150) not null unique,
       passwords varchar(255) not null,
       optcode varchar(6),
       openaccount  date default (current_date),
       opentime time default(current_time)
       )
""")

# con.execute("insert into useraccount (username,passwords,optcode,openaccount,opentime) select username,passwords,optcode,openaccount,opentime from old_useraccount")
# con.execute("drop table old_useraccount")

con.execute("""
       create table if not exists payments(
       pay_id integer primary key AUTOINCREMENT,
       booking_id int not null,
       username  varchar(70) not null,
       QR_image mediumblob not null,
       image_type varchar(50),
       amt decimal(10,2),
       status varchar(40) default('pending'),
       foreign key(booking_id) references book_appointment (book_id) 
       )
""")

con.execute("""
           create table if not exists feedback (
           feedback_id integer primary key AUTOINCREMENT,
           book_id int not null,
           username varchar(90) not null,
           fullname varchar(90) not null,
           reason varchar(150) not null,
           feedback varchar(500),
           views varchar(10) not null default('show'),
           is_read tinyint default 0,
           foreign key(book_id) references book_appointment(book_id)
           )
""")

# con.execute(" update feedback set is_read=0")
# con.execute("update feedback set views = 'show' ")


con.commit()
con.close()


@app.after_request
def no_cache(response):
    response.headers["Cache-Control"] ="no-store"
    return response    

@app.context_processor
def user_detect():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    username = session.get("username")
    admin = session.get("admin")
    try:
        cursor.execute("select book_id,reason,views from feedback where username =?",(username,))
        data = cursor.fetchall()
        cursor.execute("select count(*) from feedback  where username = ? and is_read = ?",(username,0))
        count_is_read = cursor.fetchone()[0]
    finally:
        cursor.close()
        con.close()
   
    return {"listofdata":data,"username":username,"is_read":count_is_read}

@app.route("/marks_read",methods=["POST"])
def mark_read():
    con  = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        cursor.execute("update feedback set is_read = 1")
        con.commit()
    except Exception as e :
        print(e)
    finally:
        cursor.close()
        con.close()
    print("success")
        
    return ''
    

# this is relate to the none user page 
# front Home 

@app.route("/")
def fhome():
    return render_template("fhome.html")

@app.route("/ffinddoctr",methods = ["GET","POST"])
def f_finddoctor():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    cursor.execute("select * from doctorlist;")
    data = cursor.fetchall()
    
    doctorlist =[]
    for i in data:
        img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''
        doctorlist.append({
            'id':i[0],
            'image':img,
            'imagetype':i[2],
            'name':i[3],
            'specalist':i[4],
            'year':i[5],
            'rating':i[6],
            'fees':i[7],
            'status':i[8]
        })
        
    try:
        if request.method =="POST":
            input_data = request.form.get("input")
            pattern = "%"+input_data+"%"
            
            con = sqlite3.connect(DB)
            cursor = con.cursor()
            cursor.execute("SELECT * FROM doctorlist WHERE name like ? OR specailist LIKE ? ",(pattern,pattern))
            data = cursor.fetchall()
            cursor.close()
            con.close()
            
            doctor=[]
            for i in data:
                img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''
                doctor.append(
                    {
                        'id':i[0],
                        'image':img,
                        'imagetype':i[2],
                        'name':i[3],
                        'specalist':i[4],
                        'year':i[5],
                        'rating':i[6],
                        'fees':i[7],
                        'status':i[8]
                    }
                )
            
            return render_template('ffindoctor.html',results=doctor)
    
    except mysql.connector.Error as e:
        flash("data base connection error ","error")
        return redirect(url_for('f_finddoctor'))
    finally:
        cursor.close()
        con.close()
         
    return render_template('ffindoctor.html',results=doctorlist)

@app.route("/fmyappoint",methods =["GET","POST"])
def f_myappointment():
    return render_template("fmyappoint.html")

@app.route("/abouts")
def f_about():
    return render_template("fabout.html")    

@app.route("/gotologin")
def gotologin():
    return render_template("notallowed.html")

# admin relate worked

@app.route("/admin/about")
def admin_about():
    if 'admin'  not in session:
        return redirect(url_for('login'))
    
    return render_template("aabout.html")
        

@app.route("/adminHome")
def admin_home():
    if 'admin' not in session:
        return redirect(url_for('login'))
    return render_template("ahome.html")


@app.route("/admin/adddoctor",methods =["GET","POST"])
def add_doctor():
    if 'admin' not in session:
        return redirect(url_for('login'))
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        cursor.execute("select * from doctorlist;")
        data = cursor.fetchall()
        
        doctorlist =[]
        for i in data:
            img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''
            doctorlist.append({
                'id':i[0],
                'image':img,
                'imagetype':i[2] ,
                'name':i[3],
                'specalist':i[4],
                'year':i[5],
                'rating':i[6],
                'fees':i[7],
                'status':i[8]
            }) 
            
        if request.method == "POST":
            input_data = request.form.get("input")
            pattern = "%"+input_data+"%"
            
            con = sqlite3.connect(DB)
            cursor = con.cursor()
            cursor.execute("SELECT * FROM doctorlist WHERE name like ? OR specalist LIKE ? ",(pattern,pattern))
            data = cursor.fetchall()
            
            doctor=[]
            for i in data:
                img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''
                doctor.append(
                    {
                        'id':i[0],
                        'image':img,
                        'imagetype':i[2],
                        'name':i[3],
                        'specalist':i[4],
                        'year':i[5],
                        'rating':i[6],
                        'fees':i[7],
                        'status':i[8]
                    }
                )
            return render_template("afinddoctor.html",results = doctor)
                      
    finally:
        cursor.close()
        con.close()
        
    
    return render_template("afinddoctor.html",results = doctorlist)

@app.route("/status",methods=["GET","POST"])
def status():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        if request.method =="POST":
            select_status = request.form.get("selectstatus","").strip()
            doctor_id = request.form.get("doctor_id","")
            cursor.execute("update doctorlist set status =? where doctor_id =?",(select_status,doctor_id))
            con.commit()
            
            return redirect(url_for('add_doctor'))
    finally:
        cursor.close()
        con.close()        
    
    return render_template("afinddoctor.html")


@app.route("/admin/adding",methods=["GET","POST"])
def adding_doctor():
    if 'admin' not in session:
        return redirect(url_for('login'))
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        if request.method =="POST":
            
            doctor_name = request.form.get("doctor_name","").strip()
            doctor_sp = request.form.get("doctor_sp","").strip()
            years = Decimal(request.form.get("years","").strip())
            rating = request.form.get("rating","")
            fees = Decimal(request.form.get("fees","").strip())
            f = request.files['image']
            image_data = f.read()
            image_type = f.mimetype
            
            months =request.form.get("month","")
            day_one =request.form.get("day_one","").strip()
            day_two =request.form.get("day_two","").strip()
            day_three =request.form.get("day_three","").strip()
            from_time =request.form.get("time_from","")
            to_time =request.form.get("time_to","")
            
            if not all([doctor_name,doctor_sp,years,rating,fees,f,months,day_one,
                        from_time,to_time]):
                flash("Please fill the all field ! ","error")
                return render_template("adddoctor.html")
            
            cursor.execute("select count(*) from doctorlist where name =? and specalist =?",   (doctor_name,doctor_sp))
            exists = cursor.fetchone()[0]
            if exists:
                flash(f"{doctor_name} is already available", "error")
                return redirect(url_for('adding_doctor'))
            
            cursor.execute("INSERT INTO doctorlist (image,imagetype,name,specalist,year,rating,fees) VALUES (?,?,?,?,?,?,?)",(image_data,image_type,doctor_name,doctor_sp,str(years),rating,str(fees)))
            doctor_id = cursor.lastrowid 
            
            cursor.execute("insert into doctoravailability (doctor_id,doctor_name,months,day_1,day_2,day_3,from_time,to_time) values (?,?,?,?,?,?,?,?)",(doctor_id,doctor_name,months,day_one,day_two,day_three,from_time,to_time))
            
            con.commit()  
                
            flash(f"{doctor_name} is added successfully !","success")
            return redirect(url_for('adding_doctor'))
    
    except mysql.connector.IntegrityError as e:
        flash("database are not matching ","error")
        return redirect(url_for('adding_doctor'))
    
    except mysql.connector.Error as E:
        flash("database connection error ","error")
        return redirect(url_for('adding_doctor'))
    
    return render_template("adddoctor.html")

#edit the doctor 


@app.route("/admin/edit",methods=["GET","POST"])
def edit():
    if 'admin' not in session:
        return redirect(url_for('login'))
    
    doctor_id = request.args.get("doctor_id") or request.form.get('doctor_id')
    print(doctor_id)
    
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    
    try:    
        if request.method =="POST":
            try:        
                doctor_name = request.form.get("doctor_name","").strip()
                doctor_sp = request.form.get("doctor_sp","").strip()
                years = Decimal(request.form.get("years","").strip())
                rating = request.form.get("rating","")
                fees = Decimal(request.form.get("fees","").strip())
                f = request.files.get('image')
                image_data = f.read()
                image_type = f.mimetype
                
                months =request.form.get("month","")
                day_one =request.form.get("day_one","").strip()
                day_two =request.form.get("day_two","").strip()
                day_three =request.form.get("day_three","").strip()
                from_time =request.form.get("time_from","")
                to_time =request.form.get("time_to","")
                
                if image_type == 'application/octet-stream':
                    cursor.execute("update doctorlist set name=?,specalist=?, year =?,rating=?,fees=? where doctor_id =?",(doctor_name,doctor_sp,str(years),rating,str(fees),doctor_id))
                    
                    cursor.execute("update doctoravailability set months=?,day_1=?,day_2=?,day_3=?,from_time=?,to_time=? where doctor_id =?",(months,day_one,day_two, day_three,from_time,to_time,doctor_id))
                    con.commit()
                    flash("doctor Data uploaded successfully","Error")
                    return redirect(url_for('edit',doctor_id=doctor_id))
                    
                
                cursor.execute("update doctorlist set image=?,imagetype=?,name=?,specalist=?,year =?,rating=?,fees=? where doctor_id =?",(image_data,image_type,doctor_name,doctor_sp,str(years),rating,str(fees),doctor_id))
                
                cursor.execute("update doctoravailability set months=?,day_1=?,day_2=?,day_3=?,from_time=?,to_time=? where doctor_id =?",(months,day_one,day_two,day_three,from_time,to_time,doctor_id))
                con.commit()
                
            except mysql.connector.IntegrityError as e:
                flash("database table error ","error")
                return redirect(url_for('edit',doctor_id=doctor_id))
                
                
            flash("doctor Data uploaded successfully","Error")
            return redirect(url_for('edit',doctor_id=doctor_id))
        
        cursor.execute("select * from doctorlist where doctor_id = ?",(doctor_id,))
        doctor_data = cursor.fetchall()
        doctor = []
        for i in doctor_data:
            img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''    
            doctor.append({
                'image':img,
                'imagetype':i[2],
                'name':i[3],
                'specalist':i[4],
                'year':i[5],
                'rating':i[6],
                'fees':i[7],
            })
        cursor.execute("select*from doctoravailability where doctor_id = ?",(doctor_id,))
        datas = cursor.fetchall()
        
        return render_template("aedit.html",results= doctor,datas= datas,doctor_id=doctor_id)
 
   
    except mysql.connector.Error as e:
        flash(f"Database error: {e}", "error")
        print("eeror",e)
        return redirect(url_for('edit',doctor_id=doctor_id))
    
    finally:
        cursor.close()
        con.close()
        
@app.route("/admin/delete",methods=["GET","POST"])
def del_doctor():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        cursor.execute("select * from doctorlist;")
        data = cursor.fetchall()
        
        doctorlist =[]
        for i in data:
            img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''
            doctorlist.append({
                'id':i[0],
                'image':img,
                'imagetype':i[2] ,
                'name':i[3],
                'specalist':i[4],
                'year':i[5],
                'rating':i[6],
                'fees':i[7],
                'status':i[8]
            })
        if request.method =='POST':
            doctor_id = request.form.get("doctor_id","")
            cursor.execute("delete from doctoravailability where doctor_id = ?",(doctor_id,))
            cursor.execute("delete from doctorlist where doctor_id = ?",(doctor_id,))
            con.commit()
            
            return redirect(url_for('add_doctor'))
    except mysql.connector.Error as e:
        print(f"database connection error {e}","error")
        return redirect(url_for('add_doctor'))
        
    finally:
        cursor.close()
        con.close()
    return render_template("afinddoctor.html",results = doctorlist)

@app.route("/admin/editreason",methods=["POST","GET"])
def edit_reason():
    if 'admin' not in session:
        return redirect(url_for('login'))
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    doctor_id = request.args.get("doctor_id","") or request.form.get("doctor_id","")
    
    try:
        cursor.execute("select count(*) from doctor_reason where doctor_id =?",(doctor_id,))
        row = cursor.fetchone()
        d_data = row[0] if row else None
        cursor.execute("select name from doctorlist where doctor_id=?",(doctor_id,))
        d_name = cursor.fetchone()[0]
        cursor.execute("select reason from doctor_reason where doctor_id =?",(doctor_id,))
        row_reason = cursor.fetchone()
        reason_d = row_reason[0] if row_reason else None
        if request.method == 'POST':
            d_reason = request.form.get("reason","").strip()
            
            if not d_reason:
                flash("please the filled the feild","error")
                return redirect(url_for('edit_reason',doctor_id=doctor_id))
            
            if d_data == 0 or None :
                cursor.execute("insert into doctor_reason (doctor_id,doctor_name,reason) values(?,?,?)",(doctor_id,d_name,d_reason))
                con.commit()
                flash("Reason Added Successfully !","success")
                return redirect(url_for('edit_reason',doctor_id=doctor_id))
            
            cursor.execute("update doctor_reason set reason = ? where doctor_id = ?",(d_reason,doctor_id))
            con.commit()
            flash("reason update successfully !","success")
            return redirect(url_for('edit_reason',doctor_id=doctor_id))
    
    except mysql.connector.Error as e:
        flash(f"Databse error {e}","error")
        return redirect(url_for('edit_reason',doctor_id=doctor_id))
        
    finally:
        cursor.close()
        con.close()    
    
    return render_template("adreason.html",d_data=d_data,doctor_id=doctor_id,reason_d=reason_d)

@app.route("/admin/appointment")
def a_appointment():
    if 'admin' not in session:
        return redirect(url_for('login'))
    
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        cursor.execute("SELECT * FROM book_appointment")
        alldata = cursor.fetchall()
        cursor.execute("select count(*) from book_appointment where status ='pending'")
        total_c = cursor.fetchone()[0]
        appointment_list = []
        for i in alldata:
            img = base64.b64encode(i[12]).decode('utf-8') if i[12] else ''
            appointment_list.append(
                {
                   'id':i[0],
                   'doctor_id':i[1],
                   'doctor_name':i[2],
                   'doctor_spe':i[3],
                   'fullname':i[4],
                   'day':i[8],
                   'appoint_t':i[9],
                   'date':str(i[10]),
                   'time':str(i[11]),        # time and date for to store in json, otherwiseerror
                   'image':img,
                   'imagetype':i[13],
                   'status':i[14],
                   'username':i[15]
                }
            ) 
    except mysql.connector.Error as E:
        print(f"Database Error {E}","error")
        return redirect(url_for('a_appointment'))
    
    finally:
        cursor.close()
        con.close()   

    
    return render_template('aappointment.html',results =appointment_list,total_c=total_c)

@app.route("/admin/approve",methods=["GET","POST"])
def admin_approve():
    if 'admin' not in session:
        return redirect(url_for('login'))
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    booked_id = request.args.get("book_id","")
    
    try:
        cursor.execute("select * from book_appointment where book_id = ?",(booked_id,))
        data = cursor.fetchall()
        data_1 = []
        for i in data:
            img =base64.b64encode(i[12]).decode('utf-8') if i[12] else ''     
            data_1.append({
                        'id':i[0],
                        'doctor_id':i[1],
                        'doctor_name':i[2],
                        'doctor_spe':i[3],
                        'fullname':i[4],
                        'address':i[5],
                        'phone':i[6],
                        'gmail':i[7],
                        'day':i[8],
                        'appoint_t':i[9],
                        'date':str(i[10]),
                        'time':str(i[11]),        # time afor to store in json, otherwiseerror
                        'image':img,
                        'imagetype':i[13],
                        'status':i[14],
                        'username':i[15]
            })
        
        cursor.execute("select * from payments where booking_id =?",(booked_id,))
        data1 = cursor.fetchall()
        data_2 =[]
        for i in data1:
            img =base64.b64encode(i[3]).decode('utf-8') if i[3] else ''
            data_2.append({
                'image':img,
                'imagetype':i[4],
                'fees':i[5]
            })     
             
    
    finally:
        cursor.close()
        con.close()
    return render_template("adminverification.html",data_1=data_1,data_2=data_2)


@app.route("/admin/reject",methods=["GET","POST"])
def admin_reject():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        if request.method =='POST':
            book_id = request.form.get("book_id","")
            username = request.form.get("username","").strip()
            fullname = request.form.get("fullname","").strip()
            feedback = request.form.get("reason","").strip()
            reason = f"{fullname} request is rejected "
            
            
            if not all([book_id,username,fullname,feedback]):
                print(f"data is not available","error")
                return redirect(url_for('admin_approve'))
            
            status = 'rejected'
                        
            cursor.execute("update book_appointment set status =? where book_id =?",(status,book_id))
                        
            cursor.execute("update payments set status =? where booking_id =?",(status,book_id))
            
            cursor.execute("insert into feedback (book_id,username,fullname,reason,feedback) values(?,?,?,?,?)",(book_id,username,fullname,reason,feedback))
            
            con.commit()
            return redirect(url_for('a_appointment'))
        
    except Exception as e:
        con.rollback()
        print(f"Error : {e}","error")
        return redirect(url_for('admin_approve'))
    
    except mysql.connector.Error as e:
        print(f'database connection :{e}',"error")
        return redirect(url_for('admin_approve'))
    
    finally:
        cursor.close()
        con.close()
    
    return render_template("adminverification.html")
        
@app.route("/admin/accept",methods=["GET","POST"])
def admin_accept():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        if request.method =='POST':
            book_id = request.form.get("book_id","")
            username = request.form.get("username","").strip()
            fullname = request.form.get("fullname","").strip()
            reason = f"{fullname} request is accepted "
            
            if not all([book_id,username,fullname]):
                print(f"data is not available","error")
                return redirect(url_for('admin_approve'))
            
            status = 'confirmed'
            
            cursor.execute("update book_appointment set status =? where book_id =?",(status,book_id))
            
            cursor.execute("update payments set status =? where booking_id =?",(status,book_id))
            
            cursor.execute("insert into feedback (book_id,username,fullname,reason) values(?,?,?,?)",(book_id,username,fullname,reason))
            
            con.commit()
            return redirect(url_for('a_appointment'))
        
    except Exception as e:
        con.rollback()
        print(f"Error : {e}","error")
        return redirect(url_for('admin_approve'))
    
    except mysql.connector.Error as e:
        print(f'database connection :{e}',"error")
        return redirect(url_for('admin_approve'))
    
    finally:
        cursor.close()
        con.close()
    
    return render_template("adminverification.html")  

    
# login page
@app.route("/login",methods=["GET"])
def login():
    if "username" in session:
        return redirect(url_for("home"))
    return render_template("login.html")

# home page

@app.route("/home",methods=["GET"])
def home():
    if "username" not in session:
        return redirect(url_for("fhome"))
    
    return render_template("Home.html")

# about page
@app.route("/about",methods=["GET"])
def aboutus():
    if "username" not in session:
        return redirect(url_for("fhome"))
    return render_template("about.html")


# create new page

@app.route("/createnew",methods=["GET"])
def create_new():
    return render_template("createnew.html")


# forgot password

@app.route("/forgot")
def forgot():
    return render_template("forgot.html")

sender = os.environ.get("GMAIL_SENDER")
app_password = os.environ.get("GMAIL_APP_PASSWORD")

def sends_code(to_email):
    code = str(random.randint(100000,999999))
    session['otp'] = code
    session['otp_time'] = time.time()
    session['otp_tries'] = 0
    
    msg = EmailMessage()
    msg['Subject'] = 'verification code for new Password'
    msg['From'] = sender
    msg['to'] = to_email
    msg["Message-ID"] = make_msgid()
    msg["Date"] = formatdate(localtime=True)
    
    msg.set_content(f"Your password changed verification code is {code} . It expires in 80 sec")
    
    with smtplib.SMTP_SSL("smtp.gmail.com",465,timeout=60) as s:
        s.login(sender,app_password)
        s.send_message(msg)     


@app.route("/newpassword",methods=["GET","POST"])
def newpassword():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    
    try:
        if request.method =='POST':
            gmail = request.form.get("gmails","").strip()
            password = request.form.get("password","").strip()
            harsh_code = generate_password_hash(password)
            
            if not all([gmail,password]):
                flash("fill the feild first","error")
                return redirect(url_for('newpassword'))
            
            if not harsh_code:
                flash("hash code is not generated : ")
                return redirect(url_for('newpassword'))
                  
            
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", gmail):
                            flash("Enter a valid email address", "error")
                            return redirect(url_for("newpassword"))              
                        
            if len(password) <8:
                flash("Password must be at least 8 characters long","error")
                return redirect(url_for("newpassword"))              

            
            cursor.execute("select count(*) from useraccount where username = ? ",(gmail,))
            data = cursor.fetchone()[0]
            if data==0:
                flash(f"{gmail} is not available ! ","error")
                return redirect(url_for("newpassword"))              

            
            # cursor.execute("update useraccount set password=? where username = ?",(harsh_code,gmail))
            # con.commit()
            # flash("New password create successfully ! ","success")
            print(gmail,password)
            session["pending_email"] = gmail
            session["pending_pass"]  = password
            # print(session["pending_email"],session["pending_pass"])
            try:
                sends_code(gmail)
            except Exception as e:
                flash("Could not sent email. Check and try again")
                return redirect(url_for('newpassword'))                                                         
            # print(gmail,password)
            return redirect(url_for("verification"))
        
    except mysql.connector.Error as e :
        flash("connection error","error")
        return redirect(url_for('newpassword'))
    
    finally:
        cursor.close()
        con.close() 
    return render_template("forgot.html")       

# profile relate code
# password change

@app.route("/password",methods=["GET"])
def passwords():
    if "username" not in session:
        return redirect(url_for("fhome"))
    return render_template("password.html")

# appointment history
@app.route("/history",methods=["GET","POST"])
def history():
    if 'username' not in session:
        return redirect(url_for("fhome"))
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    username = session.get("username")
    
    try:
        cursor.execute("SELECT COUNT(*) FROM book_appointment where views =? and username=? ",('show',username))
        total = cursor.fetchone()[0]
        cursor.execute("select COUNT(*) FROM book_appointment where status =? and username =? ",('confirmed',username,))
        t_complete = cursor.fetchone()[0]
        cursor.execute("select COUNT(*) FROM book_appointment where status =? and username =? ",('rejected',username))
        cancel_t = cursor.fetchone()[0]
        
        page = request.args.get("page",1,type=int)
        per_page = 5
        if page <1:
            page=1
        offset = (page-1)*per_page
        total_page = max(1,math.ceil(total/per_page))
       
        cursor.execute("select * from book_appointment where username = ? limit ? offset ?",(username,per_page,offset))
        data = cursor.fetchall()
    except mysql.connector.Error as e:
        flash("error relate to database","error")
        return redirect(url_for('history'))
    finally:
        cursor.close()
        con.close()
    
    return render_template("history.html",results=data,total=total,t_complete=t_complete,cancel_t=cancel_t,page=page,offset=offset,total_page=total_page)


## delete history data
@app.route("/deletehistory/<int:book_id>",methods=["GET","POST"])
def deleteHistory(book_id):
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:   
        cursor.execute("update book_appointment set views =? where book_id =?",('hide',book_id))
        con.commit()
    except mysql.connector.Error as e:
        print(f"database error : {e}")
        return '', 500
    
    finally:
        cursor.close()
        con.close()
    
    return ''
            
    

@app.route("/profile",methods=["GET"])
def profile():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    username = session.get("username")

    try:
        cursor.execute("select * from useraccount where username =?",(username,))
        data = cursor.fetchall()
    except mysql.connector.Error as E:
        flash("Database connection Error ","error")
        return redirect(url_for("profile"))
    finally:
        cursor.close()
        con.close()
    
    return render_template("profile.html",results=data)

# password changed
@app.route("/passwordchanged",methods=["GET","POST"])
def password_changed():
    if "username" not in session:
        return redirect(url_for("fhome"))
    
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        if request.method =="POST":
            old_pass = request.form.get("current","").strip()
            new_pass = request.form.get("newpassword","").strip()
            re_pass = request.form.get("password","").strip()
            
            new_hash = generate_password_hash(new_pass)
            username=session["username"]
            
            if not all([old_pass,new_pass,re_pass]):
                flash("please write the password first ","error")
                return redirect(url_for("password_changed"))
            if not new_hash:
                flash("Hash password is not generate ","error")
                return redirect(url_for("password_changed"))
                
            cursor.execute("SELECT passwords FROM useraccount where username =?",(username,))
            pass_row = cursor.fetchone()
                        
            if not check_password_hash(pass_row[0],old_pass):
                flash("Your current password doesnot match","error")
                return redirect(url_for("password_changed"))
            
            if len(new_pass) <8:
                flash("Password must be at least 8 characters long","error")
                return redirect(url_for("password_changed"))
            
            if new_pass != re_pass:
                flash("New password is not match","error")
                return redirect(url_for("password_changed"))
            
            cursor.execute("update useraccount set passwords=? where username = ?",(new_hash,username));
            con.commit()
            flash("Password changed successfully ! ","success")
            
            return redirect(url_for("passwords"))
    
    finally:
        cursor.close()
        con.close()
    
    return render_template("password.html")
                     
# lagout 
@app.route("/logout",methods=["GET"])
def logout():
    session.clear()
    return redirect(url_for("fhome"))
       

# this for the login page
@app.route("/loginform",methods=["GET","POST"])
def login_account():
    
    if 'admin' in session:
        return redirect(url_for('admin_home'))
    
    if 'username' in session:
        return redirect(url_for("home"))
    
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        if request.method =="POST":
            username = request.form.get("named","").strip()
            password = request.form.get("password","").strip()
            
            if not all([username,password]):
                flash("fill the feild first","error")
                return redirect(url_for("login_account"))
            
            if username =='admin' and password=='admin123':
                session["admin"] = username
                return redirect(url_for('admin_home'))
            # print(username,password)
                
            cursor.execute("SELECT COUNT(*) FROM useraccount where username =?",(username,))
            user_value = cursor.fetchone()[0]
            
            
            cursor.execute("SELECT passwords FROM useraccount where username =?",(username,))
            pass_row = cursor.fetchone()
            
            if pass_row and check_password_hash(pass_row[0],password):
                session["username"] =username
                return redirect(url_for("home"))
            
            elif user_value >=1 and not check_password_hash(pass_row[0],password):
                flash("password is wrong ! ","error")
                return redirect(url_for("login_account"))
            else:
                flash("unauthorized is wrong ! ","error")
                return redirect(url_for("login_account"))
        
    except mysql.connector.Error as e:
        flash("mysql connection Error","error")
        return redirect(url_for("login_account"))
        
    finally:
        cursor.close()
        con.close()
        
    return render_template("login.html") 


# this is for the create account of the user

def send_code(to_email):
    code = str(random.randint(100000,999999))
    session["otp"] =code
    session["otp_time"] = time.time()
    session["otp_tries"] =0
    
    msg = EmailMessage()
    msg["Subject"] = "your verification code"
    msg["From"] = sender
    msg["To"] = to_email
    msg["Message-ID"] = make_msgid()
    msg["Date"] = formatdate(localtime=True)
    
    msg.set_content(f" Your code is {code}. IT expires in 80 sec")
    
    
    with smtplib.SMTP_SSL("smtp.gmail.com",465,timeout=60) as s:
        s.login(sender,app_password)
        s.send_message(msg)
    


@app.route("/send_code",methods=["GET","POST"])
def new_account():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        if request.method =="POST":
            
            gmail = request.form.get("email","").strip().lower()
            password = request.form.get("password","").strip()
            
            
            if not all([password,gmail]):
                flash("Please fill all fields", "error")
                return redirect(url_for("new_account"))
             
                    
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", gmail):
                flash("Enter a valid email address", "error")
                return redirect(url_for("new_account"))
                
            if len(password) <8:
                flash("Password must be at least 8 characters long","error")
                return redirect(url_for("new_account"))
            
            cursor.execute("select count(*) from useraccount where username = ? limit 1",(gmail,))
            data = cursor.fetchone()[0]
            if data == 1:
                flash(f"{gmail} is already in used","error")
                return redirect(url_for("new_account"))
            session["pending_email"] = gmail
            session["pending_pass"]  = password
            
            try:
                send_code(gmail)
            except Exception as e:     
                flash("Could not send email. Check the address and try again.", "error")
                return redirect(url_for("new_account"))
                    
            return redirect(url_for("verification"))
            
    except mysql.connector.Error:
        flash("database connection error , please try again","error")
        return redirect(url_for("new_account"))
        
        
    finally:
        cursor.close()
        con.close() 
    
    return render_template("createnew.html")

@app.route("/verification")
def verification():
    if "pending_email" not in session:
        print(session["pending_email"])
        return redirect(url_for('new_account'))
    gmail = session["pending_email"]
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    cursor.execute("select count(*) from useraccount where username = ? limit 1",(gmail,))
    data = cursor.fetchone()
    new_data = data[0]
    cursor.close()
    con.close()
    return render_template("verif.html",email =session["pending_email"],new_data=new_data)


@app.route("/getverification",methods =["GET","POST"])
def verify():
    if "pending_email" not in session:
        return redirect(url_for('new_account'))
    
    if time.time() - session.get("otp_time",0)>80:
        flash("Code expired. Please sign up again.", "error")
        return redirect(url_for('new_account'))
    
    session["otp_tries"] = session.get("otp_tries",0)+1
    if session["otp_tries"] >3:
        flash("Too many attempts. Please sign up again.", "error")
        return redirect(url_for('new_account'))
    
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    if request.form.get("code", "").strip() != session.get("otp"):
        flash("Wrong code please try again", "error")
        return redirect(url_for("verification"))
    try:
        passwords = session["pending_pass"]
        gmail = session["pending_email"]
        hash_pass = generate_password_hash(passwords)
        cursor.execute("select count(*) from useraccount where username = ? limit 1",(gmail,))
        data = cursor.fetchone()[0]
        if data == 1:
            cursor.execute("update useraccount set passwords=? where username = ?",(hash_pass,gmail))
            con.commit()
            flash("New password is created successfully ! ","success")
            for k in ("otp", "otp_time", "otp_tries", "pending_email", "pending_pass"):
                    session.pop(k, None) 
            return redirect(url_for("login"))
        cursor.execute("insert into useraccount (username,passwords,optcode) values(?,?,?)",   (session ["pending_email"],hash_pass,session["otp"]))       
        con.commit()
        flash("New account is created successfully ! ","success")
         
    finally:
        cursor.close()
        con.close()
    for k in ("otp", "otp_time", "otp_tries", "pending_email", "pending_pass"):
        session.pop(k, None)            
    
    return redirect(url_for("login"))



### show all data  relate doctor ....

@app.route("/userfind",methods =["GET","POST"])
def showing():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        cursor.execute("select * from doctorlist;")
        data = cursor.fetchall()
        doctorlist =[]
        for i in data:
            img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''
            doctorlist.append({
                'id':i[0],
                'image':img,
                'imagetype':i[2],
                'name':i[3],
                'specalist':i[4],
                'year':i[5],
                'rating':i[6],
                'fees':i[7],
                'status':i[8]
            })
        
        if request.method =="POST":
            input_data = request.form.get("input")
            pattern = "%"+input_data+"%"
            
            con = sqlite3.connect(DB)
            cursor = con.cursor()
            cursor.execute("SELECT * FROM doctorlist WHERE name like ? OR specalist LIKE ? ",(pattern,pattern))
            data = cursor.fetchall()
            
            doctor=[]
            for i in data:
                img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''
                doctor.append(
                    {
                        'id':i[0],
                        'image':img,
                        'imagetype':i[2],
                        'name':i[3],
                        'specalist':i[4],
                        'year':i[5],
                        'rating':i[6],
                        'fees':i[7],
                        'status':i[8]
                    }
                )
            
            return render_template('ffindoctor.html',results=doctor)

             
    finally:
        cursor.close()
        con.close()
    
    return render_template('ffindoctor.html',results=doctorlist)

@app.route("/finddoctor",methods =["GET","POST"])
def show():
    if "username" not in session:
        return redirect(url_for("fhome"))
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        cursor.execute("select * from doctorlist;")
        data = cursor.fetchall()
        doctorlist =[]
        for i in data:
            img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''
            doctorlist.append({
                'id':i[0],
                'image':img,
                'imagetype':i[2],
                'name':i[3],
                'specalist':i[4],
                'year':i[5],
                'rating':i[6],
                'fees':i[7],
                'status':i[8]
            })
        
        if request.method =="POST":
            input_data = request.form.get("input")
            pattern = "%"+input_data+"%"
            
            con = sqlite3.connect(DB)
            cursor = con.cursor()
            cursor.execute("SELECT * FROM doctorlist WHERE name like ? OR specalist LIKE ? ",(pattern,pattern))
            data = cursor.fetchall()
            
            doctor=[]
            for i in data:
                img = base64.b64encode(i[1]).decode('utf-8') if i[1] else ''
                doctor.append(
                    {
                        'id':i[0],
                        'image':img,
                        'imagetype':i[2],
                        'name':i[3],
                        'specalist':i[4],
                        'year':i[5],
                        'rating':i[6],
                        'fees':i[7],
                        'status':i[8]
                    }
                )
            
            return render_template('finddoctor.html',results=doctor)

             
    finally:
        cursor.close()
        con.close()
    
    return render_template('finddoctor.html',results=doctorlist)

# not available
@app.route("/disable/<int:doctor_id>")
def disable(doctor_id):
    if "username" not in session:
        return redirect(url_for("gotologin"))
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    cursor.execute("select reason from doctor_reason where doctor_id = ?", (doctor_id,))
    data = cursor.fetchone()[0]
    return render_template("disable.html",data = data)
    

#  booked the doctor 

@app.route("/booked/<int:doctor_id>")
def take_appointment(doctor_id):
    if "username" not in session:
        return redirect(url_for("gotologin"))
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    cursor.execute("select * from  doctoravailability where doctor_id = ?;",(doctor_id,))
    data = cursor.fetchall()
    time_a=[]
    for i in data:
            start =datetime.strptime(i[7], "%H:%M").strftime("%I:%M %p")
            end = datetime.strptime(i[8], "%H:%M").strftime("%I:%M %p")
            time_a.append((start,end))
    cursor.close()
    con.close()
    
    return render_template("book.html",results = data,time_a=time_a)

# image relate worked
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024*1024

# booking appointment or fill form

@app.route("/fillform",methods=["POST","GET"])
def fillforms(): 
    
    doctor_id = request.values.get("doctor_id", "").strip()   # works for GET and POST
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    try:
        cursor.execute("select * from  doctorlist where doctor_id = ?", (doctor_id,))
        data = cursor.fetchall()
        
        cursor.execute("select * from  doctoravailability where doctor_id = ?",(doctor_id,))
        data2 = cursor.fetchall()
        time_a=[]
        for i in data2:
            start =datetime.strptime(i[7], "%H:%M").strftime("%I:%M %p")
            end = datetime.strptime(i[8], "%H:%M").strftime("%I:%M %p")
            time_a.append((start,end))
        
        
        cursor.execute("""
                      select strftime('%H:%M', from_time) || case when cast(strftime('%H', from_time) as integer) < 12 then ' AM' else ' PM' end,
                    strftime('%H:%M', to_time) || case when cast(strftime('%H', to_time) as integer) < 12 then ' AM' else 'PM' end from doctoravailability WHERE doctor_id = ?""", (doctor_id,))
        time_data = cursor.fetchall()
        
        if not data:
            flash("Doctor_id was not found", "error")
            return redirect(url_for("fillforms"))
    
        if not data2:
            flash("Doctor_id was not found", "error")
            return redirect(url_for("fillforms"))
        img = data[0][1]
        img_type = data[0][2]
        doctor_name = data[0][3]
        doctor_specialist = data[0][4]
        doctor_fee = data[0][7]
        a_date =data2[0][3]
        from_t = time_data[0][0]
        to_t = time_data[0][1]
        username = session.get("username")
        
        
            
        if request.method =='POST':
            fullname = request.form.get("named","").strip()
            district = request.form.get("district","").strip()
            day = request.form.get("day","").strip()
            municipality = request.form.get("Municipality","").strip()
            ward = request.form.get("ward","").strip()
            phone = request.form.get("phone","").strip()
            email = request.form.get("email","").strip().lower() 
            fulladdress = district+" "+municipality+" "+ward
            fulldate = a_date+" "+day
            appoint_t = f"{from_t} - {to_t}"
            
            # print({ "named": fullname, "district": district, "day": day,"Municipality": municipality, "ward": ward,"phone": phone, "email": email, "doctor_name": doctor_name})
            
            #  image relate worked
            f = request.files['image']
            image_data = f.read()
            image_type = f.mimetype
            
            
            if not image_data and image_type:
                flash("image isnot insert ","error")
                return render_template("book.html",doctor_id=doctor_id,results=data2,time_a=time_a)
                
            
            if not all([fullname,username,district,municipality,ward,day,phone,email,doctor_name,doctor_specialist]):
                flash("Please fill all fields", "error")
                return render_template("book.html",doctor_id=doctor_id,results=data2,time_a=time_a)
            
            
            if not re.fullmatch(r"9[78][0-9]{8}",phone):
                flash("Enter a valid 10 digit phone number", "error")
                return render_template("book.html",doctor_id=doctor_id,results=data2,time_a=time_a)
        
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                flash("Enter a valid email address", "error")
                return render_template("book.html",doctor_id=doctor_id,results=data2,time_a=time_a)
            
            cursor.execute("select count(*) from book_appointment where  (doctor_id =? and day_name = ?) and status = ?",(doctor_id,day,'confirmed'))
            
            book_seat = cursor.fetchone()[0]
            
            if book_seat == 8 :
                flash(f"Sorry! All 8 appointment slots for this {day} are already booked. Please select another day. Thank you for your understanding!","error")
                return render_template("book.html",doctor_id=doctor_id,results=data2,time_a=time_a)

            
            cursor.execute("SELECT 1 FROM book_appointment WHERE doctor_name = ? AND phone = ? AND day_name = ? AND datetime(booking_data || ' ' || booking_time) >= datetime('now', '-24 hours') LIMIT 1", (doctor_name, phone, day))
            if cursor.fetchone():
                flash("You already booked this doctor for that day", "error")
                return render_template("book.html",doctor_id=doctor_id,results=data2,time_a=time_a)
            
            
            cursor.execute("insert into book_appointment (doctor_id,doctor_name,specailist,fullname,address,phone,gmail,day_name,appoint_time,image,imagetype,username) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(doctor_id,doctor_name,doctor_specialist,fullname,fulladdress,phone,email,fulldate,appoint_t,img,img_type,username))
            book_id =  cursor.lastrowid
            print(book_id)
            
            cursor.execute("insert into payments (booking_id,username,QR_image,image_type,amt) values (?,?,?,?,?)",(book_id,username,image_data,image_type,doctor_fee))
             
            con.commit() 
            
            return redirect(url_for("booked"))                   
    
    except Exception as e:
        con.rollback()
        flash(f"Error : {e}","error")
        return render_template("book.html",doctor_id=doctor_id,results=data2,time_a=time_a)
        
    
    except mysql.connector.Error as e:
        flash(f"unable to connect the database {e}","error")
        return render_template("book.html",doctor_id=doctor_id,results=data2,time_a=time_a)
        
            
    finally:
        cursor.close()
        con.close()
    print(time_a)    
    return render_template("book.html",results=data2,time_a=time_a)
        

@app.route("/booked_s",methods =["GET"])
def booked():
    return render_template("booked.html")

# this is for the myappointment of the project
@app.route("/show_appointment",methods=["GET","POST"])
def show_Appoint():
    if "username" not in session:
        return redirect(url_for("fhome"))
    con = sqlite3.connect(DB)
    try:
        cursor = con.cursor()
        cursor.execute("SELECT * FROM book_appointment WHERE datetime(booking_data || ' ' || booking_time) >= datetime('now', '-24 hours') AND datetime(booking_data || ' ' || booking_time) <= datetime('now')")
        alldata = cursor.fetchall()
        appointment_list = []
        for i in alldata:
            img = base64.b64encode(i[12]).decode('utf-8') if i[12] else ''
            appointment_list.append(
                {
                    'id':i[0],
                    'doctor_id':i[1],
                    'doctor_name':i[2],
                    'doctor_spe':i[3],
                    'fullname':i[4],
                    'day':i[8],
                    'appoint_t':i[9],
                    'date':str(i[10]),
                    'time':str(i[11]),        # time and date for to store in json, otherwiseerror
                    'image':img,
                    'imagetype':i[13],
                    'status':i[14],
                    'username':i[15]
                }
            )          
        if request.method =='POST':
                input = request.form.get("input","").strip()
                pattern ="%"+input+"%"
                cursor.execute("select * from book_appointment where (doctor_name like ? or fullname like ?) and datetime(booking_data || ' ' || booking_time) between datetime('now', '-24 hours', 'localtime') and datetime('now', 'localtime') ",    (pattern,pattern))
                data = cursor.fetchall()
                data_1 = []
                for i in data:
                    img =base64.b64encode(i[12]).decode('utf-8') if i[12] else ''     
                    data_1.append(   {
                                        'id':i[0],
                                        'doctor_id':i[1],
                                        'doctor_name':i[2],
                                        'doctor_spe':i[3],
                                        'fullname':i[4],
                                        'day':i[8],
                                        'appoint_t':i[9],
                                        'date':str(i[10]),
                                        'time':str(i[11]),        # time and date for to store in json, otherwiseerror
                                        'image':img,
                                        'imagetype':i[13],
                                        'status':i[14],
                                        'username':i[15]
                                    })
                
                return render_template("myappointment.html",results = data_1)
        
        if request.method == 'POST':
            select_value = request.form.get("filter","").strip()
            # session["appoint"] = {'select_v':select_value}
            order = {
                        "alphabet":"fullname asc",
                        "first":"book_id asc",
                        "last":"book_id desc"
                    }
            if select_value not in order:
                return redirect(url_for("show_Appoint"))
            
            
            cursor.execute(f"select * from book_appointment where TIMESTAMP(booking_data, booking_time) BETWEEN NOW() - INTERVAL 24 HOUR AND NOW() order by {order[select_value]}")
            data = cursor.fetchall()
            return render_template("myappointment.html",results = datachange(data),select_value=select_value)
            
        
    except mysql.connector.Error as e:
        print(f"databse connection {e}","error") 
        return redirect('show_Appoint')

    finally:
        cursor.close()
        con.close()
        
    return render_template("myappointment.html",results = appointment_list)          
    

@app.route("/view")
def views():
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    booked_id = request.args.get("book_id","")
    
    try:
        cursor.execute("select * from book_appointment where book_id = ?",(booked_id,))
        data = cursor.fetchall()
        data_1 = []
        for i in data:
            img =base64.b64encode(i[12]).decode('utf-8') if i[12] else ''     
            data_1.append({
        
                         'id':i[0],
                         'doctor_id':i[1],
                         'doctor_name':i[2],
                         'doctor_spe':i[3],
                         'fullname':i[4],
                         'address':i[5],
                         'phone':i[6],
                         'gmail':i[7],
                         'day':i[8],
                         'appoint_t':i[9],
                         'date':str(i[10]),
                         'time':str(i[11]),        # time afor to store in json, otherwiseerror
                         'image':img,
                         'imagetype':i[13],
                         'status':i[14],
                         'username':i[15]
            })
        
        cursor.execute("select * from payments where booking_id =?",(booked_id,))
        data1 = cursor.fetchall()
        data_2 =[]
        for i in data1:
            img =base64.b64encode(i[3]).decode('utf-8') if i[3] else ''
            data_2.append({
                'image':img,
                'imagetype':i[4],
                'fees':i[5]
            })     
        
        cursor.execute("select feedback from feedback where book_id =?",(booked_id,))
        data_3 = cursor.fetchone()
        resp=''
        if  not data_3:
            resp='' 
        else:
            resp = data_3[0]
            
    
    finally:
        cursor.close()
        con.close()
    
    return render_template("view.html",result1 = data_1,data_2=data_2,resp=resp)

@app.route("/hide/<int:fd_id>",methods=["GET","POST"])
def hide_d(fd_id):
    con = sqlite3.connect(DB)
    cursor = con.cursor()
    
    try:
        cursor.execute("update feedback set views=? where book_id=?",('hide',fd_id,))
        con.commit()
    except mysql.connector.Error as e:
        print(f"database error : {e}")
        return '', 500
    
    finally:
        cursor.close()
        con.close()
    
    return ''

def datachange(row):
    data = []
    for i in row:
        img = base64.b64encode(i[10]).decode('utf-8') if i[10] else ''
        data.append(   {
                            'id':i[0],
                            'doctor_id':i[1],
                            'doctor_name':i[2],
                            'doctor_spe':i[3],
                            'fullname':i[4],
                            'day':i[8],
                            'appoint_t':i[9],
                            'date':str(i[10]),
                            'time':str(i[11]),        # time and date for to store in json, otherwiseerror
                            'image':img,
                            'imagetype':i[13],
                            'status':i[14],
                            'username':i[15]
                        })
    return data    
    
if __name__ =='__main__':
    app.run(debug=True)