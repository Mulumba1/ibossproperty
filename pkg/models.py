from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Enum

db = SQLAlchemy()


class State(db.Model):
    __tablename__ = 'states'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, index=True)
    lgas = db.relationship('Lga', backref='state', cascade='all, delete-orphan', lazy=True)
    cities = db.relationship('City', backref='state', cascade='all, delete-orphan', lazy=True)


class City(db.Model):
    __tablename__ = 'cities'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    state_id = db.Column(db.Integer, db.ForeignKey('states.id'))
    properties = db.relationship('Property', backref='city', lazy=True)


class Lga(db.Model):
    __tablename__ = 'lgas'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, index=True)
    state_id = db.Column(db.Integer, db.ForeignKey('states.id'), nullable=False)

    

class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    properties = db.relationship('Property', backref='category', lazy=True)



property_features = db.Table('property_features',
    db.Column('property_id', db.Integer, db.ForeignKey('properties.id'), primary_key=True),
    db.Column('feature_id', db.Integer, db.ForeignKey('features.id'), primary_key=True)
)



class Property(db.Model):
    __tablename__ = "properties"
    id = db.Column(db.Integer, primary_key=True)
    
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    size = db.Column(db.String(120), nullable=True)
    bedrooms = db.Column(db.Integer, nullable=True)
    ref = db.Column(db.String(200), nullable=False, unique=True)
    price = db.Column(db.Numeric(12, 2), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    property_type_id = db.Column(db.Integer, db.ForeignKey('property_types.id'), nullable=False)
    city_id = db.Column(db.Integer, db.ForeignKey('cities.id'), nullable=False) 
    property_subtype = db.Column(db.String(100), nullable=True) # 'bungalow', 'duplex', 'commercial', etc.
    purpose = db.Column(db.Enum('sale', 'rent', name='property_purpose_enum'), nullable=False)
    is_distress = db.Column(db.Boolean, default=False)
    
    date_added = db.Column(db.DateTime, default=datetime.utcnow)
    images = db.relationship('PropertyImage', backref='property', cascade='all, delete-orphan', lazy=True)
    features = db.relationship('Feature', secondary=property_features, lazy='subquery',
                               backref=db.backref('properties', lazy=True))
    


class PropertyType(db.Model):
    __tablename__ = "property_types"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), unique=True, nullable=False)  # e.g., land, house, office
    properties = db.relationship("Property", backref="property_type", lazy=True)


class Feature(db.Model):
    __tablename__ = 'features'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)


class PropertyImage(db.Model):
    __tablename__ = 'property_images'
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)






class Admin(db.Model):
    __tablename__ = 'admins'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False) 
    password = db.Column(db.Text, nullable=False)
    last_login = db.Column(db.DateTime, default=datetime.utcnow)


class NewsletterSubscriber(db.Model):
    __tablename__ = 'newsletter_subscribers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    subscribed_at = db.Column(db.DateTime, default=datetime.utcnow)


class ContactUs(db.Model):
    __tablename__ = 'contact_us'
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    subject = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(10), default="unread") 
    contact_date = db.Column(db.DateTime, default=datetime.utcnow) 
    

class BlogPost(db.Model):
    __tablename__ = 'blog_posts'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text, nullable=False)
    author_name = db.Column(db.String(100), nullable=False)
    is_featured = db.Column(db.Boolean, default=True)
    source_link = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    images = db.relationship('BlogImage', backref='blog_post', cascade='all, delete-orphan', lazy=True)


class BlogImage(db.Model):
    __tablename__ = 'blog_images'
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    blog_post_id = db.Column(db.Integer, db.ForeignKey('blog_posts.id'), nullable=False)



class Advertisement(db.Model):
    """
    Represents a third-party advertisement or promotional content slot.
    """
    __tablename__ = 'advertisements'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    image_filename = db.Column(db.String(255), nullable=False)
    link_url = db.Column(db.String(500), nullable=False)
    alt_text = db.Column(db.String(255), nullable=True)
    placement_type = db.Column(db.String(50), default='sidebar', nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    end_date = db.Column(db.DateTime, nullable=True) # Used for scheduled campaigns
    clicks = db.Column(db.Integer, default=0, nullable=False)
    views = db.Column(db.Integer, default=0, nullable=False)

    def __repr__(self):
        return f'<Advertisement {self.id}: {self.title} ({self.placement_type})>'

    def increment_view(self):
        """Increments the view count for the ad."""
        self.views += 1
        db.session.add(self)

    def increment_click(self):
        """Increments the click count for the ad."""
        self.clicks += 1
        db.session.add(self)