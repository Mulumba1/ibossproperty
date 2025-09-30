import os, random, uuid, string
import csv
from flask import Response
from flask import request
from uuid import uuid4
from datetime import datetime
from functools import wraps
from flask import render_template,request,redirect,flash,url_for,session,g,flash,jsonify,send_file
from sqlalchemy import or_
from io import BytesIO
from fpdf import FPDF
from flask_mail import Mail, Message
from pkg import app, Mail
from math import ceil
from pkg import csrf
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename 
from werkzeug.datastructures import FileStorage 
from pkg.models import db,ContactUs,BlogPost,BlogImage,Property,PropertyImage, Admin, State,Lga, Category, Feature, PropertyType, City, NewsletterSubscriber, Advertisement
from pkg.property_forms import PropertyForm
from pkg.register_forms import RegisterForm
from pkg.advertisement_forms import AdvertisementForm
from pkg.utils import get_properties_by_type, get_properties_by_state, get_other_states,add_watermark





def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash("Please log in first!", "warning")
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function


ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png'}

def allowed_file(filename):
    """Check if the file extension is allowed."""
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS




@app.route('/admin/add-property', methods=['GET', 'POST'])
@admin_required
def add_property():
    unread_messages = ContactUs.query.filter_by(status="unread").count()

    # Load dynamic choices from DB
    states = State.query.order_by(State.name).all()
    categories = Category.query.order_by(Category.name).all()
    features = Feature.query.order_by(Feature.name).all()
    types = PropertyType.query.order_by(PropertyType.name).all()
    cities = City.query.order_by(City.name).all()
    form = PropertyForm()

    form.property_type.choices = [(t.id, t.name) for t in types]
    form.state.choices = [(s.id, s.name) for s in states]
    form.city.choices = [(c.id, c.name) for c in cities]
    form.category.choices = [(c.id, c.name) for c in categories]
    form.features.choices = [(f.id, f.name) for f in features]

    if form.validate_on_submit():
        try:
            ref = generate_ref()

            new_property = Property(
                ref=ref,
                title=form.title.data,
                description=form.description.data,
                price=form.price.data,
                size=form.size.data,
                category_id=form.category.data,
                property_type_id=form.property_type.data,
                property_subtype=form.property_subtype.data,
                purpose=form.purpose.data,
                city_id=form.city.data,
                is_distress=True if form.is_distress.data == "yes" else False
            )
            db.session.add(new_property)
            db.session.flush()  
            # Attach selected features
            for fid in form.features.data:
                feature = Feature.query.get(fid)
                if feature:
                    new_property.features.append(feature)

            # Handle image uploads
            for file in form.images.data:
                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    unique_filename = f"{ref}-{filename}"
                    file_path = os.path.join(app.config['UPLOAD_FOLDER_IMAGES'], unique_filename)
                    file.save(file_path)
                    watermark_path = os.path.join(app.root_path, "static/images/watermarkimg.png")
                    add_watermark(file_path, watermark_path)
                    image = PropertyImage(filename=unique_filename, property_id=new_property.id)
                    db.session.add(image)

            db.session.commit()
            flash(f"Property uploaded successfully! Ref: {ref}", "success")
            return redirect(url_for('property_list'))

        except Exception as e:
            db.session.rollback()
            flash(f"Error uploading property: {e}", "danger")

    return render_template(
        'admin/admin_dashboard/add_property.html',
        form=form,
        unread_messages=unread_messages,
        current_admin=g.admin,
        states=states,
        categories=categories,
        features=features,
        property_types=types,
        cities=cities
    )



@app.route('/admin/upload_image', methods=['POST'])
@admin_required
def upload_image():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in request'}), 400

    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    try:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER_IMAGES'], filename)
        
        if not os.path.exists(app.config['UPLOAD_FOLDER_IMAGES']):
            os.makedirs(app.config['UPLOAD_FOLDER_IMAGES'])

        file.save(filepath)
        logo_path = os.path.join(app.root_path, "static/images/logo.png")
        add_watermark(filepath, logo_path)

        return jsonify({'location': url_for('static', filename=f'uploads/{filename}', _external=True)})
    
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500





@app.route('/admin/manage_blog/', methods=['GET'])
@admin_required
def manage_blog():
    search_query = request.args.get('search', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 10  # Number of posts per page

    query = BlogPost.query.order_by(BlogPost.created_at.desc())

    if search_query:
        query = query.filter(BlogPost.title.ilike(f'%{search_query}%'))

    total_posts = query.count()
    blog_posts = query.offset((page - 1) * per_page).limit(per_page).all()
    total_pages = ceil(total_posts / per_page)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':  # AJAX request
        return jsonify({
            'html': render_template('admin/admin_dashboard/blog_posts_table.html', 
                                blog_posts=blog_posts, 
                                current_page=page, 
                                total_pages=total_pages, 
                                search_query=search_query)
    })


    return render_template('admin/admin_dashboard/manage_blog.html', 
                           blog_posts=blog_posts, 
                           search_query=search_query, 
                           total_pages=total_pages, 
                           current_page=page, current_admin=g.admin)





@app.route('/admin/create_blog/', methods=['GET', 'POST'])
@admin_required
def create_blog():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        author_name = request.form['author']
        source = request.form['source']
        is_featured = 'is_featured' in request.form  

        new_post = BlogPost(
            title=title, 
            content=content, 
            author_name=author_name, 
            source_link=source,
            is_featured=is_featured,
            created_at=datetime.utcnow()
        )
        db.session.add(new_post)
        db.session.commit()

        # handle images
        if 'pics' in request.files:
            files = request.files.getlist('pics')  
            for file in files:
                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    file_path = os.path.join(app.config['UPLOAD_FOLDER_IMAGES'], filename)
                    file.save(file_path)

                    blog_image = BlogImage(
                        filename=filename,   
                        blog_post_id=new_post.id
                    )
                    db.session.add(blog_image)

            db.session.commit()  

        flash('Blog post created successfully!', 'success')
        return redirect(url_for('manage_blog'))

    return render_template('admin/admin_dashboard/create_blog.html', current_admin=g.admin)




@app.route('/admin/edit_blog_post/<int:post_id>', methods=['GET', 'POST'])
@admin_required
def edit_blog_post(post_id):
    post = BlogPost.query.get_or_404(post_id)

    if request.method == 'POST':
        post.title = request.form['title']
        post.content = request.form['content']
        post.is_featured = 'is_featured' in request.form

        db.session.commit()
        flash('Blog post updated successfully!', 'success')
        return redirect(url_for('manage_blog'))

    return render_template('admin/admin_dashboard/edit_blog_post.html', post=post, current_admin=g.admin)



@app.route('/admin/delete_blog_post/<int:post_id>', methods=['GET'])
@admin_required
def delete_blog_post(post_id):
    post = BlogPost.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()

    flash('Blog post deleted successfully!', 'danger')
    return redirect(url_for('manage_blog'))


@app.route('/admin/view_blog_post/<int:post_id>')
def view_blog_post(post_id):
    post = BlogPost.query.get_or_404(post_id)
    return render_template('admin/admin_dashboard/view_post.html', post=post)





@app.route('/admin/messages/')
@admin_required
def manage_messages():
    """Display all contact messages in the admin panel with pagination."""
    page = request.args.get('page', 1, type=int)  
    per_page = 10 

    messages_paginated = ContactUs.query.order_by(ContactUs.contact_date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    unread_messages = ContactUs.query.filter_by(status="unread").count()
    message = ContactUs.query.filter_by().count()

    ContactUs.query.filter_by(status="unread").update({"status": "read"})
    db.session.commit()

    session['unread_messages'] = 0

    return render_template('admin/admin_dashboard/manage_messages.html', 
                           messages=messages_paginated, 
                           unread_messages=unread_messages, 
                           message=message,
                           current_admin=g.admin)



@app.route('/admin/messages/delete/<int:message_id>/')
@admin_required
def delete_message(message_id):
    """Delete a contact message using a GET request."""
    message = ContactUs.query.get_or_404(message_id)
    
    db.session.delete(message)
    db.session.commit()

    flash('Message deleted successfully', 'success')
    return redirect(url_for('manage_messages'))



@app.route('/admin/messages/reply/', methods=['POST'])
def reply_message():
    """Send a reply via email."""
    email = request.form.get('email')
    subject = request.form.get('subject')
    content = request.form.get('content')

    if not email or not content:
        flash('Email and message content are required', 'danger')
        return redirect(url_for('manage_messages'))

    try:
        msg = EmailMessage(
            subject=f"RE: {subject}",
            body=content,
            to=[email]
        )
        msg.send()
        flash('Reply sent successfully', 'success')
    except Exception as e:
        flash(f'Error sending email: {str(e)}', 'danger')

    return redirect(url_for('manage_messages'))





@app.route('/admin/send-mail/', methods=['GET', 'POST'])
@admin_required
def send_mail():
    """Allow admin to send emails to users."""
    if request.method == 'POST':
        recipient = request.form.get('recipient')
        subject = request.form.get('subject')
        message = request.form.get('message')

        if not recipient or not subject or not message:
            flash('All fields are required', 'danger')
            return redirect(url_for('send_mail'))

        try:
            email = EmailMessage(subject, message, to=[recipient])
            email.send()
            flash('Email sent successfully!', 'success')
        except Exception as e:
            flash(f'Error sending email: {str(e)}', 'danger')

        return redirect(url_for('send_mail'))

    return render_template('admin/admin_dashboard/send_mail.html', current_admin=g.admin)



@app.route("/admin/newsletter-subscribers")
@admin_required
def newsletter_subscribers():
    subscribers = NewsletterSubscriber.query.order_by(NewsletterSubscriber.id.desc()).all()
    return render_template("admin/admin_dashboard/newsletter_subscribers.html", subscribers=subscribers)



def generate_ref():
    now = datetime.now()
    year_str = str(now.year).zfill(4)
    month_str = str(now.month).zfill(2)

    # Get the latest property by ID (assuming ref was always properly formatted)
    latest_property = Property.query.order_by(Property.id.desc()).first()

    if latest_property and latest_property.ref.startswith("IBP"):
        try:
            last_serial = int(latest_property.ref[-4:])
            serial_number = last_serial + 1
        except ValueError:
            serial_number = 1
    else:
        serial_number = 1

    serial_str = str(serial_number).zfill(4)
    return f"IBP{year_str}{month_str}{serial_str}"




@app.route('/admin/properties/edit/<int:id>/', methods=['GET', 'POST'])
@admin_required
def edit_property(id):
    property = Property.query.get_or_404(id)
    states = State.query.order_by(State.name).all()
    categories = Category.query.order_by(Category.name).all()
    features = Feature.query.order_by(Feature.name).all()
    types = PropertyType.query.order_by(PropertyType.name).all()
    form = PropertyForm(obj=property)

    # Populate dropdowns BEFORE validate_on_submit
    form.property_type.choices = [(t.id, t.name) for t in types]
    form.state.choices = [(s.id, s.name) for s in states]
    form.category.choices = [(c.id, c.name) for c in categories]
    form.features.choices = [(f.id, f.name) for f in features]

    # Handle cities dynamically
    if form.state.data:
        cities = City.query.filter_by(state_id=form.state.data).order_by(City.name).all()
    else:
        cities = City.query.filter_by(state_id=property.city.state_id).order_by(City.name).all()
    if property.city and property.city.id not in [c.id for c in cities]:
        cities.append(property.city)
    form.city.choices = [(c.id, c.name) for c in cities]

    if form.validate_on_submit():
        try:
            property.title = form.title.data
            property.description = form.description.data
            property.price = form.price.data
            property.size = form.size.data
            property.category_id = form.category.data
            property.property_type_id = form.property_type.data
            property.property_subtype = form.property_subtype.data
            property.purpose = form.purpose.data
            property.city_id = form.city.data
            property.is_distress = True if form.is_distress.data == "yes" else False

            # Update features
            property.features.clear()
            for fid in form.features.data:
                feature = Feature.query.get(fid)
                if feature:
                    property.features.append(feature)

            # ----------------------------
            # Handle deleted images
            delete_ids = request.form.getlist("delete_images")
            if delete_ids:
                for img_id in delete_ids:
                    img = PropertyImage.query.get(int(img_id))
                    if img:
                        # Delete file from filesystem
                        file_path = os.path.join(app.config['UPLOAD_FOLDER_IMAGES'], img.filename)
                        if os.path.exists(file_path):
                            os.remove(file_path)
                        db.session.delete(img)

            # Handle new uploaded images
            for file in form.images.data:
                if isinstance(file, FileStorage) and file.filename and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    file_path = os.path.join(app.config['UPLOAD_FOLDER_IMAGES'], filename)
                    file.save(file_path)
                    image = PropertyImage(filename=filename, property_id=property.id)
                    db.session.add(image)
            db.session.commit()
            flash("Property updated successfully!", "success")
            return redirect(url_for('manage_properties'))

        except Exception as e:
            db.session.rollback()
            flash(f"Error updating property: {e}", "danger")

    else:
        print("⚠️ Form not valid:", form.errors)

    return render_template(
        'admin/admin_dashboard/edit_property.html',
        form=form,
        property=property,
        states=states,
        categories=categories,
        features=features,
        property_types=types,
        cities=cities,
        current_admin=g.admin
    )


@app.route('/admin/properties/delete/<int:id>/', methods=['POST'])
@admin_required
def delete_property(id):
    property = Property.query.get_or_404(id)
    db.session.delete(property)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Property deleted successfully!'})





@app.route('/admin/properties/')
def manage_properties():
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('search', '').strip()

    query = Property.query
    if search_query:
        query = query.filter(
            or_(
                Property.title.ilike(f"%{search_query}%"),
                Property.ref.ilike(f"%{search_query}%")
            )
        )

    properties = query.paginate(page=page, per_page=10)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'html': render_template('admin/admin_dashboard/properties_table.html', properties=properties)})

    return render_template(
        'admin/admin_dashboard/manage_properties.html',
        properties=properties,
        search_query=search_query,
        current_admin=g.admin
    )


@app.route('/admin/messages/mark_read/', methods=['POST'])
def mark_messages_read():
    unread_messages = ContactUs.query.filter_by(status="unread").all()

    if unread_messages:
        for message in unread_messages:
            message.status = "read"
        db.session.commit()

    return jsonify({"success": True, "message": "All messages marked as read"})





@app.context_processor
def inject_unread_messages():
    unread_messages = ContactUs.query.filter_by(status="unread").count()
    return dict(unread_messages=unread_messages)



@app.route("/admin/logout/")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    flash("You have been logged out.", "info")
    return redirect(url_for("admin_login"))



@app.route('/admin/settings/', methods=['GET', 'POST'])
@admin_required
def admin_settings():
    admin = g.admin

    if request.method == 'POST':
        admin_name = request.form.get('admin_name')
        admin_email = request.form.get('admin_email')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        profile_pic = request.files.get('profile_pic')

        if admin_name:
            admin.admin_name = admin_name
        
        if admin_email:
            admin.admin_email = admin_email

        if new_password and confirm_password:
            if new_password == confirm_password:
                admin.admin_password = generate_password_hash(new_password)
            else:
                flash("Passwords do not match!", "danger")
                return redirect(url_for('admin_settings'))

        if profile_pic:
            profile_pic_filename = f"admin_{admin.admin_id}.jpg"
            profile_pic_path = os.path.join(app.config['UPLOAD_FOLDER_IMAGES'], profile_pic_filename)
            profile_pic.save(profile_pic_path)
            admin.admin_profile_pic = profile_pic_filename  

        db.session.commit()
        flash("Settings updated successfully!", "success")
        return redirect(url_for('admin_settings'))

    return render_template('admin/admin_dashboard/settings.html', admin=admin, current_admin=g.admin)




@app.route("/admin/register/", methods=["GET", "POST"])
def register_admin():
    form = RegisterForm()
    if form.validate_on_submit():
        # Hash the password
        hashed_pw = generate_password_hash(form.password.data)

        # Create and save admin
        new_admin = Admin(
            name=form.name.data,
            email=form.email.data,
            password=hashed_pw,
        )
        db.session.add(new_admin)
        db.session.commit()
        flash("Admin registered successfully!", "success")
        return redirect(url_for('admin_login'))  

    return render_template("admin/register.html", form=form)




@app.route("/admin/login/", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form["email"].strip()
        password = request.form["password"]

        admin = Admin.query.filter_by(email=email).first()

        if admin and check_password_hash(admin.password, password):
            # Update last login
            admin.last_login = datetime.utcnow()
            db.session.commit()

            # Store in session
            session["admin_id"] = admin.id
            session["admin_name"] = admin.name  

            flash("Login successful!", "success")
            return redirect(url_for("admin_dashboard"))  

        flash("Invalid email or password!", "danger")

    return render_template("admin/login.html")







@app.route('/admin/dashboard/')
@admin_required
def admin_dashboard():
    total_properties = Property.query.count()
    unread_messages = ContactUs.query.filter_by(status="unread").count()

    houses_for_sale = get_properties_by_type("sale", ["house", "duplex", "bungalow"])
    lands_for_sale = get_properties_by_type("sale", ["land", "plot"])
    apartments_for_rent = get_properties_by_type("rent", ["house", "flat"])
    offices_shops_warehouses = get_properties_by_type("sale", ["office", "warehouse", "shop"])
    lagos_properties = get_properties_by_state("Lagos")
    abuja_properties = get_properties_by_state("Abuja")
    port_properties = get_properties_by_state("Port Harcourt")
    other_states = get_other_states()
    

    recent_properties = Property.query.order_by(Property.date_added.desc()).limit(20).all()

    return render_template(
        'admin/admin_dashboard/dashboard.html',
        total_properties=total_properties,
        unread_messages=unread_messages,
        houses_for_sale=houses_for_sale,
        lands_for_sale=lands_for_sale,
        apartments_for_rent=apartments_for_rent,
        offices_shops_warehouses=offices_shops_warehouses,
        lagos_properties=lagos_properties,
        abuja_properties=abuja_properties,
        port_properties=port_properties,
        other_states=other_states,
        recent_properties=recent_properties,
        current_admin=g.admin
    )



@app.context_processor
def inject_admin():
    """
    Injects current_admin into all templates.
    Safe fallback: returns None if g.admin is not set.
    """
    return dict(current_admin=getattr(g, "admin", None))



@app.route('/admin/ads')
def manage_ads():
    ads = Advertisement.query.order_by(Advertisement.id.desc()).all()
    return render_template('admin/admin_dashboard/manage_ads.html', ads=ads)


@app.route('/admin/ads/add', methods=['GET', 'POST'])
def add_ad():
    if request.method == 'POST':
        title = request.form['title']
        link_url = request.form['link_url']
        placement_type = request.form['placement_type']
        alt_text = request.form.get('alt_text', '')

        file = request.files['image']
        filename = None
        if file:
            filename = secure_filename(file.filename)
            os.makedirs(app.config['UPLOAD_FOLDER_ADS'], exist_ok=True)
            file.save(os.path.join(app.config['UPLOAD_FOLDER_ADS'], filename))

        ad = Advertisement(
            title=title,
            link_url=link_url,
            placement_type=placement_type,
            alt_text=alt_text,
            image_filename=filename,
            is_active=bool(request.form.get('is_active'))
        )
        db.session.add(ad)
        db.session.commit()

        flash('Advertisement added successfully!', 'success')
        return redirect(url_for('manage_ads'))

    return render_template('admin/admin_dashboard/add_ad.html')


@app.route('/admin/ads/edit/<int:ad_id>', methods=['GET', 'POST'])
def edit_ad(ad_id):
    ad = Advertisement.query.get_or_404(ad_id)

    if request.method == 'POST':
        ad.title = request.form['title']
        ad.link_url = request.form['link_url']
        ad.placement_type = request.form['placement_type']
        ad.alt_text = request.form.get('alt_text', '')
        ad.is_active = bool(request.form.get('is_active'))

        file = request.files['image']
        if file:
            filename = secure_filename(file.filename)
            os.makedirs(app.config['UPLOAD_FOLDER_ADS'], exist_ok=True)
            file.save(os.path.join(app.config['UPLOAD_FOLDER_ADS'], filename))
            ad.image_filename = filename

        db.session.commit()
        flash('Advertisement updated successfully!', 'success')
        return redirect(url_for('manage_ads'))

    return render_template('admin/admin_dashboard/edit_ad.html', ad=ad)


@app.route('/admin/ads/delete/<int:ad_id>', methods=['POST'])
def delete_ad(ad_id):
    ad = Advertisement.query.get_or_404(ad_id)
    db.session.delete(ad)
    db.session.commit()
    flash('Advertisement deleted successfully!', 'success')
    return redirect(url_for('manage_ads'))
