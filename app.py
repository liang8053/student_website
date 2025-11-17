import os
import cloudinary
import cloudinary.uploader
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Blog, Message
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# 初始化 Cloudinary（从环境变量读取）
cloudinary.config(
    cloud_name=os.environ.get("CLOUDINARY_CLOUD_NAME"),
    api_key=os.environ.get("CLOUDINARY_API_KEY"),
    api_secret=os.environ.get("CLOUDINARY_API_SECRET"),
    secure=True
)

# 初始化数据库和登录
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def upload_to_cloudinary(file):
    if not file or file.filename == '':
        return None
    try:
        result = cloudinary.uploader.upload(
            file,
            folder="student_website",
            quality="auto:good",
            fetch_format="auto"
        )
        return result['secure_url']
    except Exception as e:
        print("Upload error:", e)
        return None

# ========== Routes ==========
@app.route('/')
def index():
    blogs = Blog.query.order_by(Blog.timestamp.desc()).all()
    return render_template('index.html', blogs=blogs)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']
        if User.query.filter_by(username=username).first():
            flash('用户名已存在')
        elif User.query.filter_by(email=email).first():
            flash('邮箱已被注册')
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('注册成功！请登录')
            return redirect('/login')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.check_password(request.form['password']):
            login_user(user)
            return redirect('/')
        flash('用户名或密码错误')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/')

@app.route('/blog/<int:blog_id>')
def blog_detail(blog_id):
    blog = Blog.query.get_or_404(blog_id)
    return render_template('blog.html', blog=blog, edit_mode=False)

@app.route('/blog/edit/<int:blog_id>', methods=['GET', 'POST'])
@login_required
def edit_blog(blog_id):
    blog = Blog.query.get_or_404(blog_id)
    if blog.author != current_user:
        flash('无权编辑')
        return redirect('/')
    if request.method == 'POST':
        blog.title = request.form['title']
        blog.content = request.form['content']
        if 'image' in request.files:
            url = upload_to_cloudinary(request.files['image'])
            if url:
                blog.image = url
        db.session.commit()
        flash('更新成功')
        return redirect(f'/blog/{blog.id}')
    return render_template('blog.html', blog=blog, edit_mode=True)

@app.route('/blog/new', methods=['GET', 'POST'])
@login_required
def new_blog():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        image_url = upload_to_cloudinary(request.files.get('image'))
        blog = Blog(title=title, content=content, image=image_url, author=current_user)
        db.session.add(blog)
        db.session.commit()
        return redirect(f'/blog/{blog.id}')
    return render_template('blog.html', edit_mode=True, new=True)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        email = request.form['email']
        if User.query.filter(User.email == email, User.id != current_user.id).first():
            flash('邮箱已被占用')
        else:
            current_user.email = email
            if 'avatar' in request.files:
                url = upload_to_cloudinary(request.files['avatar'])
                if url:
                    current_user.avatar = url
            db.session.commit()
            flash('资料已更新')
    return render_template('profile.html')

@app.route('/messages', methods=['GET', 'POST'])
def messages():
    if request.method == 'POST':
        if not current_user.is_authenticated:
            flash('请先登录')
            return redirect('/login')
        content = request.form.get('content', '').strip()
        if content:
            msg = Message(content=content, user=current_user)
            db.session.add(msg)
            db.session.commit()
            return redirect('/messages')
        flash('留言不能为空')
    
    all_messages = Message.query.order_by(Message.timestamp.desc()).all()
    return render_template('messages.html', messages=all_messages)

# 初始化数据库
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)