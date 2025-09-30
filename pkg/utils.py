from PIL import Image, ImageDraw, ImageFont
import os, random, uuid, string, logging
from uuid import uuid4
from datetime import datetime
from functools import wraps
from flask import render_template,request,redirect,flash,url_for,make_response,session,flash,jsonify,send_file, Response
from sqlalchemy import or_, not_
from werkzeug.security import generate_password_hash, check_password_hash
from pkg import app, mail
from pkg.models import db,State,Category,Property, City, PropertyType, Feature, Advertisement



def get_filtered_properties(args, page=1, per_page=12):
    q = args.get("q", "").strip()
    category = args.get("category")
    ptype = args.get("type")
    state = args.get("state")
    purpose = args.get("purpose")
    min_price = args.get("min_price", type=float)
    max_price = args.get("max_price", type=float)
    status = args.get("status")
    sort = args.get("sort", "newest")
    distress = args.get("distress", type=int) 

    # Always join City once (safe for search + state filtering)
    query = Property.query.join(City)

    # Search filter
    if q:
        query = query.filter(
            (Property.title.ilike(f"%{q}%")) |
            (Property.ref.ilike(f"%{q}%")) |
            (City.name.ilike(f"%{q}%"))
        )

    # Category filter
    if category:
        query = query.filter(Property.category_id == category)

    # Property type filter
    if ptype:
        query = query.filter(Property.property_type_id == ptype)

    # State filter
    if state:
        query = query.filter(City.state_id == state)

    # Purpose filter
    if purpose:
        query = query.filter(Property.purpose == purpose)

    # Status filter (if you later add Property.status column)
    if status:
        query = query.filter(Property.status == status)
    # Distress sale filter
    if distress:
        query = query.filter(Property.is_distress == True)

    # Price range filter
    if min_price:
        query = query.filter(Property.price >= min_price)
    if max_price:
        query = query.filter(Property.price <= max_price)

    # Sorting
    if sort == "price_low":
        query = query.order_by(Property.price.asc())
    elif sort == "price_high":
        query = query.order_by(Property.price.desc())
    else:  # newest first
        query = query.order_by(Property.date_added.desc())

    # ✅ Return paginated results
    return query.paginate(page=page, per_page=per_page, error_out=False)





def get_properties_by_type(purpose, type_keywords, limit=20):
    """
    Fetch properties by purpose (sale/rent) and property type keywords.
    Example:
        get_properties_by_type("sale", ["house", "duplex"])
        get_properties_by_type("rent", ["apartment", "flat"])
    """
    if isinstance(type_keywords, str):
        type_keywords = [type_keywords]  # make sure it's a list

    filters = [PropertyType.name.ilike(f"%{kw}%") for kw in type_keywords]

    return (
        Property.query.join(PropertyType)
        .filter(
            Property.purpose == purpose,
            or_(*filters)   # match any keyword
        )
        .order_by(Property.date_added.desc())
        .limit(limit)
        .all()
    )




def get_properties_by_state(state_name, limit=20):
    """
    Fetch properties by state name (case-insensitive).
    Example:
        get_properties_by_state("Lagos")
    """
    return (
        Property.query
        .join(City)        # Property → City
        .join(State)       # City → State
        .filter(State.name.ilike(f"%{state_name}%"))
        .order_by(Property.date_added.desc())
        .limit(limit)
        .all()
    )


def get_properties_by_city(city_name, limit=20):
    """
    Fetch properties by city name (case-insensitive).
    Example:
        get_properties_by_city("Ikeja")
    """
    return (
        Property.query
        .join(City)   # Property → City
        .filter(City.name.ilike(f"%{city_name}%"))
        .order_by(Property.date_added.desc())
        .limit(limit)
        .all()
    )




def get_other_states(limit=20):
    """
    Fetch properties from all states except Abuja, Lagos, and Port Harcourt (case-insensitive, partial match).
    """
    excluded_states = ["Lagos", "Abuja", "Port Harcourt"]

    query = (
        Property.query
        .join(City)
        .join(State)
        .filter(
            not_(
                State.name.ilike("%Lagos%")
            ),
            not_(
                State.name.ilike("%Abuja%")
            ),
            not_(
                State.name.ilike("%Port Harcourt%")
            )
        )
        .order_by(Property.date_added.desc())
        .limit(limit)
    )

    return query.all()







@app.route('/api/properties')
def api_properties():
    from flask import request
    purpose = request.args.get('purpose')
    page = request.args.get('page', 1, type=int)
    per_page = 12  # adjust as needed

    # start with base query
    query = Property.query.order_by(Property.date_added.desc())

    if purpose == 'sale':
        properties = get_properties_by_type("sale", ["house", "duplex", "bungalow"], limit=None)
    elif purpose == 'rent':
        properties = get_properties_by_type("rent", ["house", "flat"], limit=None)
    elif purpose == 'landsale':
        properties = get_properties_by_type("sale", ["land", "plot"], limit=None)
    elif purpose == 'office':
        properties = get_properties_by_type("sale", ["office", "warehouse", "shop"], limit=None)
    elif purpose == 'lagos':
        properties = get_properties_by_state("Lagos", limit=None)
    elif purpose == 'Abuja':
        properties = get_properties_by_state("Abuja", limit=None)
    elif purpose == 'portharcourt':
        properties = get_properties_by_state("Port Harcourt", limit=None)
    elif purpose == 'otherstates':
        properties = get_other_states(limit=None)
    else:  
        properties = None  

    if properties is not None:
        if isinstance(properties, list):
            query = Property.query.filter(Property.id.in_([p.id for p in properties]))
        else:
            query = properties  

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return render_template(
        'user/_property_grid.html',
        properties=pagination.items,
        pagination=pagination,
        purpose=purpose or "all"
    )




def add_watermark(image_path, watermark_path, position="bottom_right", opacity=128, circle=True):
    base = Image.open(image_path).convert("RGBA")
    watermark = Image.open(watermark_path).convert("RGBA")

    ratio = base.width * 0.25 / watermark.width
    new_size = (int(watermark.width * ratio), int(watermark.height * ratio))
    watermark = watermark.resize(new_size, Image.Resampling.LANCZOS)

    
    if circle:
        mask = Image.new("L", watermark.size, 0)
        draw = ImageDraw.Draw(mask)
        # Use a slightly smaller ellipse to avoid jagged edges on the border
        draw.ellipse((2, 2, watermark.size[0] - 2, watermark.size[1] - 2), fill=255)
        # Combine the new circular mask with the original alpha channel
        alpha_channel = watermark.getchannel('A')
        new_alpha = Image.composite(mask, alpha_channel, mask)
        watermark.putalpha(new_alpha)

    if opacity < 255:
        alpha = watermark.getchannel('A')
        alpha = alpha.point(lambda p: p * (opacity / 255))
        watermark.putalpha(alpha)

    # Positioning
    margin = 20
    if position == "bottom_right":
        pos = (base.width - watermark.width - margin, base.height - watermark.height - margin)
    elif position == "bottom_left":
        pos = (margin, base.height - watermark.height - margin)
    elif position == "top_left":
        pos = (margin, margin)
    elif position == "top_right":
        pos = (base.width - watermark.width - margin, margin)
    else:  # center
        pos = ((base.width - watermark.width) // 2, (base.height - watermark.height) // 2)

    # Merge
    watermarked = base.copy()
    watermarked.paste(watermark, pos, mask=watermark)

    # Save the final image, converting to RGB for broader compatibility
    watermarked = watermarked.convert("RGB")
    watermarked.save(image_path, quality=95)



def build_sitemap_xml(pages, include_images=False):
    """
    Helper to build sitemap XML.
    Supports optional image tags for better SEO.
    """
    xml_content = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xmlns_images = ' xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"' if include_images else ''
    xml_content += f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"{xmlns_images}>\n'

    for page in pages:
        xml_content += "  <url>\n"
        xml_content += f"    <loc>{page['loc']}</loc>\n"
        xml_content += f"    <lastmod>{page['lastmod']}</lastmod>\n"
        xml_content += f"    <changefreq>{page['changefreq']}</changefreq>\n"
        xml_content += f"    <priority>{page['priority']}</priority>\n"

        # Add images if enabled
        if include_images and page.get('images'):
            for img_url in page['images']:
                xml_content += "    <image:image>\n"
                xml_content += f"      <image:loc>{img_url}</image:loc>\n"
                xml_content += "    </image:image>\n"

        xml_content += "  </url>\n"

    xml_content += '</urlset>\n'
    return Response(xml_content, mimetype='application/xml')





def get_random_ad_data(placement='sidebar'):
    """Fetches a random, active ad object for a specific placement.""" 
    
    active_ads = Advertisement.query.filter(
        Advertisement.is_active == True,
        Advertisement.placement_type == placement
    ).all()

    if not active_ads:
        return None

    # Return the *model object* itself
    random_ad = random.choice(active_ads)
    return random_ad 