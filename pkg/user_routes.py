import os, random, uuid, string
import logging,urllib.parse, bleach
from uuid import uuid4
from datetime import datetime
from functools import wraps
from flask import render_template,request,redirect,flash,url_for,make_response,session,flash,jsonify,send_file, Response,  abort
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.sql import func, or_
from pkg import app, mail
from pkg.models import db,State,Category,Lga,Property,NewsletterSubscriber,ContactUs,PropertyImage ,BlogPost,BlogImage, City, PropertyType, Feature, Advertisement
from pkg.utils import get_filtered_properties, get_properties_by_type, get_properties_by_state, get_other_states, build_sitemap_xml, get_random_ad_data





def login_required(f):
    @wraps(f) 
    def check_login(*args, **kwargs):
        if session.get('useronline') != None:
            return f(*args, **kwargs)
        else:
            flash('You must be logged in to access this page',category='error')
            return redirect(url_for('login'))
    return check_login


logging.basicConfig(level=logging.ERROR)



@app.route('/')
def home():
    recent_news = BlogPost.query.order_by(BlogPost.created_at.desc()).limit(4).all()
    properties = Property.query.order_by(Property.id.desc()).all()
    page = request.args.get("page", 1, type=int)
    pagination = Property.query.paginate(page=page, per_page=6)
    properties = get_filtered_properties(request.args, page=page, per_page=6)
    types = PropertyType.query.all()
    states = State.query.all()
    categories = Category.query.all()
    houses_for_sale = get_properties_by_type("sale", ["house", "duplex", "bungalow"])
    lands_for_sale = get_properties_by_type("sale", ["land", "plot"])
    apartments_for_rent = get_properties_by_type("rent", ["house", "flat"])
    offices_shops_warehouses = get_properties_by_type("sale", ["office", "warehouse", "shop"])
    lagos_properties = get_properties_by_state("Lagos")
    abuja_properties = get_properties_by_state("Abuja")
    port_properties = get_properties_by_state("Port Harcourt")
    other_states = get_other_states()

    return render_template(
        'user/index.html',
        properties=properties,
        categories=categories,
        types=types,
        states=states,
        houses_for_sale=houses_for_sale,
        lands_for_sale=lands_for_sale,
        apartments_for_rent=apartments_for_rent,
        offices_shops_warehouses=offices_shops_warehouses,
        lagos_properties=lagos_properties,
        abuja_properties=abuja_properties,
        port_properties=port_properties,
        pagination=pagination,
        recent_news =recent_news,
        other_states=other_states
    )




@app.route('/property-list')
def property_list():
    page = request.args.get("page", 1, type=int)
    properties = get_filtered_properties(request.args, page=page, per_page=12)  

    categories = Category.query.all()
    types = PropertyType.query.all()
    states = State.query.all()
    page_title = "Explore Our Properties"
    page_subtitle = "Find your next home, office, or land for sale and rent."
    canonical_url = request.base_url
    return render_template("user/property-list.html",
                           properties=properties,
                            page_title=page_title,
                            page_subtitle=page_subtitle,
                           categories=categories,
                           types=types,
                           canonical_url=canonical_url,
                           states=states)





@app.route('/property/<int:id>')
def property_details(id):
    property_item = Property.query.get_or_404(id)
    message = f"Hello, I am interested in the property: {property_item.title}, with reference number: {property_item.ref}. Please send me more details."
    whatsapp_url = f"https://wa.me/2347069741483?text={urllib.parse.quote(message)}"

    subject = f"Property Inquiry - Ref {property_item.ref}"
    body = f"Hello,\n\nI am interested in the property: {property_item.title}, with reference number: {property_item.ref}. Please send me more details.\n\nThank you."
    email_url = f"mailto:inquiry@ibossproperty.com?subject={urllib.parse.quote(subject)}&body={urllib.parse.quote(body)}"

    similar_properties = Property.query.filter(
        (Property.category_id == property_item.category_id) &
        (Property.city_id == property_item.city_id) &
        (Property.id != property_item.id)
    ).limit(6).all()

    if not similar_properties:
        similar_properties = Property.query.filter(
            (Property.category_id == property_item.category_id) &
            (Property.id != property_item.id)
        ).limit(6).all()
        
       
    canonical_url = request.base_url

    if property_item.property_type and property_item.property_type.name.lower() == "land":
        return render_template(
            'user/land-details.html',
            property_item=property_item,
            similar_properties=similar_properties,
            whatsapp_url=whatsapp_url,
            email_url=email_url,
            canonical_url=canonical_url
        )
    else:
        return render_template(
            'user/property-details.html',
            property_item=property_item,
            similar_properties=similar_properties,
            whatsapp_url=whatsapp_url,
            email_url=email_url,
            canonical_url=canonical_url
        )


@app.route("/newsletter/", methods=['POST'])
def newsletter():
    email = request.form.get('email')

    if not email:
        flash('You need to enter your email address to subscribe', 'error')
        return redirect('/')

    # Check if email already exists
    existing = NewsletterSubscriber.query.filter_by(email=email).first()
    if existing:
        flash('This email is already subscribed to our newsletter.', 'info')
        return redirect('/')

    # Add new subscriber
    subscriber = NewsletterSubscriber(email=email)
    db.session.add(subscriber)
    db.session.commit()
    
    flash('Thank you for subscribing to our monthly newsletter!', 'success')
    return redirect('/')




@app.route('/blog/')
def blog_list():
    page_title = "Insights & Updates"
    page_subtitle = "Your trusted source for real estate trends and property tips."
    recent_news = BlogPost.query.order_by(BlogPost.created_at.desc()).limit(4).all()
    featured_news = BlogPost.query.filter_by(is_featured=True).limit(4).all()
    older_news = BlogPost.query.order_by(BlogPost.created_at.asc()).limit(10).all()

    # Sanitize content for each post
    for post in recent_news + featured_news + older_news:
        post.clean_content = bleach.clean(post.content, strip=True)
    
    # Add canonical URL to the context
    canonical_url = request.base_url
    
    return render_template('user/blog.html',
                           recent_news=recent_news,
                           featured_news=featured_news,
                           older_news=older_news,
                           page_title=page_title,
                           page_subtitle=page_subtitle,
                           canonical_url=canonical_url)





@app.route('/blog/<int:post_id>/')
def blog_details(post_id):
    post = BlogPost.query.get_or_404(post_id)
    distress_properties = Property.query.filter_by(is_distress=True)\
        .order_by(Property.date_added.desc()).limit(5).all()

    allowed_tags = ['strong', 'b', 'i', 'em', 'p', 'br', 'ul', 'li', 'ol']
    post.clean_content = bleach.clean(post.content, tags=allowed_tags, strip=True)
    keywords = [word for word in post.title.split() if len(word) > 3]

    related_articles = []
    if keywords:
        related_articles = BlogPost.query.filter(
            BlogPost.id != post.id,
            or_(*[BlogPost.title.ilike(f"%{word}%") for word in keywords])
        ).order_by(BlogPost.created_at.desc()).limit(5).all()

    # Canonical URL
    canonical_url = request.base_url

    return render_template(
        'user/blog_details.html',
        post=post,
        related_articles=related_articles,
        distress_properties=distress_properties,
        canonical_url=canonical_url
    )


@app.route('/state/cities/<int:state_id>', methods=['GET'])
def get_cities_by_state(state_id):
    cities = City.query.filter_by(state_id=state_id).order_by(City.id).all()
    return jsonify([{"id": c.id, "name": c.name} for c in cities])




@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        first_name = request.form.get("first_name")
        last_name = request.form.get("last_name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        subject = request.form.get("subject")
        message = request.form.get("message")

        # Save to DB
        new_message = ContactUs(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            subject=subject,
            message=message
        )
        db.session.add(new_message)
        db.session.commit()

        flash("Your message has been sent! We’ll get back to you soon.", "success")
        return redirect(url_for('contact'))

    canonical_url = request.base_url
    return render_template("user/contact.html", canonical_url=canonical_url)




@app.route("/book-evaluation", methods=["GET", "POST"])
def book_evaluation():
    page_title = "Insights & Updates"
    page_subtitle = "Your trusted source for real estate trends and property tips."
    if request.method == "POST":
        contact = ContactUs(
            first_name=request.form["first_name"],
            last_name=request.form["last_name"],
            email=request.form["email"],
            phone=request.form["phone"],
            subject=request.form["subject"],
            message=request.form["message"]
        )
        db.session.add(contact)
        db.session.commit()
        flash("✅ Your evaluation request has been submitted successfully!", "success")
        return redirect(url_for("book_evaluation"))

    canonical_url = request.base_url
    return render_template("user/book_evaluation.html", 
                           page_title=page_title,
                           page_subtitle=page_subtitle,
                           canonical_url=canonical_url)





@app.route('/properties/<purpose>/<ptype>')
def filter_properties(purpose, ptype):
    property_type = PropertyType.query.filter(
        PropertyType.name.ilike(ptype)  # case-insensitive match
    ).first()

    if not property_type:
        flash("Property type not found.", "warning")
        return redirect(url_for("property_list"))

    # Query based on purpose (sale/rent) and property type
    properties = Property.query.filter_by(
        purpose=purpose,
        property_type_id=property_type.id
    ).order_by(Property.date_added.desc()).all()

    categories = Category.query.all()
    types = PropertyType.query.all()
    states = State.query.all()

    canonical_url = request.base_url
    return render_template("user/property-list.html",
                           properties=properties,
                           categories=categories,
                           types=types,
                           states=states,
                           canonical_url=canonical_url)



@app.context_processor
def inject_property_types():
    def get_type_id(name):
        obj = PropertyType.query.filter_by(name=name).first()
        return obj.id if obj else None
        
    distress_properties = Property.query.filter_by(is_distress=True).limit(5).all()

    return {
        'current_year': datetime.now().year,
        'house_type_id': get_type_id('House'),
        'land_type_id': get_type_id('Land'),
        'apartment_type_id': get_type_id('Apartment'),
        'office_type_id': get_type_id('Office Space'),
        'shop_type_id': get_type_id('Shop'),
        'warehouse_type_id': get_type_id('Warehouse'),
        'others_type_id': get_type_id('Others'),
        'distress_properties': distress_properties,
    }





def render_error_page(code, title, message, error_id=None):
    return render_template(
        "user/error.html",
        error_code=code,
        error_title=title,
        error_message=message,
        error_id=error_id
    ), code




# 404 Not Found
@app.errorhandler(404)
def page_not_found(e):
    return render_error_page(
        404,
        "Page Not Found",
        "We're sorry, the page you were looking for doesn't exist. It might have been moved or deleted."
    )

# 500 Internal Server Error
@app.errorhandler(500)
def internal_server_error(e):
    error_id = str(uuid.uuid4())
    logging.error(f"Internal Server Error: {e} | URL: {request.url} | ID: {error_id}")
    return render_error_page(
        500,
        "Internal Server Error",
        "Oops! Something went wrong on our end. Our team has been notified. Please try again later.",
        error_id
    )

# Generic Error Handler
@app.errorhandler(Exception)
def handle_exception(e):
    error_id = str(uuid.uuid4())
    logging.error(f"Unexpected Error: {e} | URL: {request.url} | ID: {error_id}")
    return render_error_page(
        500,
        "Unexpected Error",
        "An unexpected error occurred. We are working to fix it.",
        error_id
    )




@app.route('/sitemap-properties.xml', methods=['GET'])
def properties_sitemap():
    """
    Sitemap for property pages with image support for better SEO (Google Images).
    """
    properties = Property.query.with_entities(
        Property.id, Property.updated_at, Property.created_at
    ).all()

    pages = []
    for prop in properties:
        lastmod = (prop.updated_at or prop.created_at or datetime.utcnow()).strftime('%Y-%m-%dT%H:%M:%S+00:00')
        
        # Fetch images for the property
        images = PropertyImage.query.filter_by(property_id=prop.id).all()
        image_urls = [url_for('static', filename=f'uploads/{img.filename}', _external=True) for img in images]

        pages.append({
            'loc': url_for('property_details', id=prop.id, _external=True),
            'lastmod': lastmod,
            'changefreq': 'weekly',
            'priority': '0.8',
            'images': image_urls
        })

    return build_sitemap_xml(pages, include_images=True)



@app.route('/sitemap-blogs.xml', methods=['GET'])
def blogs_sitemap():
    posts = BlogPost.query.with_entities(
        BlogPost.id, BlogPost.updated_at, BlogPost.created_at
    ).all()

    pages = []
    for post in posts:
        lastmod = (post.updated_at or post.created_at or datetime.utcnow()).strftime('%Y-%m-%dT%H:%M:%S+00:00')
        pages.append({
            'loc': url_for('blog_details', post_id=post.id, _external=True),
            'lastmod': lastmod,
            'changefreq': 'weekly',
            'priority': '0.7'
        })

    return build_sitemap_xml(pages)



@app.route('/sitemap-static.xml', methods=['GET'])
def static_sitemap():
    today = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S+00:00')

    static_routes = [
        ('home', {}, 'daily', '1.0'),
        ('contact', {}, 'monthly', '0.5'),
        ('blog_list', {}, 'daily', '0.8'),
        ('property_list', {}, 'daily', '0.9'),
        ('book_evaluation', {}, 'monthly', '0.4'),  # reduced priority
    ]

    pages = []
    for route, params, changefreq, priority in static_routes:
        pages.append({
            'loc': url_for(route, _external=True, **params),
            'lastmod': today,
            'changefreq': changefreq,
            'priority': priority
        })

    return build_sitemap_xml(pages)



@app.route('/sitemap.xml', methods=['GET'])
def sitemap_home():
    """
    Sitemap index linking to separate sitemaps for better SEO.
    """
    today = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S+00:00')

    sitemaps = [
        {'loc': url_for('static_sitemap', _external=True), 'lastmod': today},
        {'loc': url_for('properties_sitemap', _external=True), 'lastmod': today},
        {'loc': url_for('blogs_sitemap', _external=True), 'lastmod': today},
    ]

    xml_content = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml_content += '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'

    for sm in sitemaps:
        xml_content += "  <sitemap>\n"
        xml_content += f"    <loc>{sm['loc']}</loc>\n"
        xml_content += f"    <lastmod>{sm['lastmod']}</lastmod>\n"
        xml_content += "  </sitemap>\n"

    xml_content += '</sitemapindex>\n'

    return Response(xml_content, mimetype='application/xml')


@app.route('/robots.txt')
def robots_txt():
    """
    Dynamically generates robots.txt for SEO.
    """
    lines = [
        "User-Agent: *",
        "Disallow: /admin/",
        "Disallow: /auth/",
        f"Sitemap: {url_for('sitemap_home', _external=True)}"
    ]
    return Response("\n".join(lines), mimetype="text/plain")



@app.route('/ad/redirect/<int:ad_id>')
def ad_redirect(ad_id):
    ad = Advertisement.query.get_or_404(ad_id)  
    ad.increment_click()
    db.session.commit()

    if not ad.link_url:
        abort(400, description="No target URL set for this ad")  

    return redirect(ad.link_url)




@app.route("/api/ad/random")
def random_ad():
    placement = request.args.get("placement", "sidebar")
    ad = Advertisement.query.filter_by(
        placement_type=placement, is_active=True
    ).order_by(func.random()).first()
    
    if not ad:
        # fallback to any active ad
        ad = Advertisement.query.filter_by(is_active=True).order_by(func.random()).first()
        if not ad:
            return jsonify({"error": "No ads available"}), 404

    ad.increment_view()
    db.session.commit()

    return jsonify({
        "id": ad.id,
        "image_url": url_for("static", filename=f"ads/{ad.image_filename}"),
        "link_url": url_for("ad_redirect", ad_id=ad.id),
        "alt_text": ad.alt_text or ad.title or "Advertisement"
    })


@app.route('/sell')
def sell_page():
    page_title = "Sell Your Property"
    page_subtitle = "Partner with iBoss Property to reach the right buyers quickly."
    return render_template("user/sell.html", page_title=page_title, page_subtitle=page_subtitle)
