from datetime import date
from flask_wtf import FlaskForm
from flask_wtf.file import FileField
from wtforms import BooleanField, DateField, DecimalField, IntegerField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, Regexp, ValidationError

USERNAME = Regexp(r"^[A-Za-z0-9_]+$", message="Use letters, numbers, and underscores only.")


class RegisterForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=30), USERNAME])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=12, max=128), Regexp(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^\w\s]).+$", message="Use upper, lower, number, and symbol.")])
    confirm = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Create account")


class LoginForm(FlaskForm):
    identity = StringField("Username or email", validators=[DataRequired(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    remember = BooleanField("Remember me")
    submit = SubmitField("Sign in")


class ProfileForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=30), USERNAME])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=254)])
    submit = SubmitField("Save profile")


class ProductForm(FlaskForm):
    name = StringField("Product name", validators=[DataRequired(), Length(min=2, max=120)])
    description = TextAreaField("Description", validators=[DataRequired(), Length(min=10, max=4000)])
    price = DecimalField("Price", validators=[DataRequired(), NumberRange(min=0.01, max=100000)], places=2)
    quantity = IntegerField("Stock quantity", validators=[DataRequired(), NumberRange(min=0, max=1000000)])
    category_id = SelectField("Category", coerce=int, validators=[DataRequired()])
    manufacturer = StringField("Manufacturer", validators=[DataRequired(), Length(min=2, max=120)])
    expiry_date = DateField("Expiry date", validators=[DataRequired()])
    image = FileField("Product image", validators=[Optional()])
    submit = SubmitField("Save product")

    def validate_expiry_date(self, field):
        if field.data <= date.today():
            raise ValidationError("Expiry date must be in the future.")


class CategoryForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(min=2, max=80)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Save category")


class CartQuantityForm(FlaskForm):
    quantity = IntegerField("Quantity", validators=[DataRequired(), NumberRange(min=1, max=1000)])
    submit = SubmitField("Update")


class CheckoutForm(FlaskForm):
    shipping_address = TextAreaField("Shipping address", validators=[DataRequired(), Length(min=10, max=500)])
    submit = SubmitField("Place secure order")


class StatusForm(FlaskForm):
    status = SelectField("Status", choices=[("pending", "Pending"), ("processing", "Processing"), ("shipped", "Shipped"), ("completed", "Completed"), ("cancelled", "Cancelled")], validators=[DataRequired()])
    submit = SubmitField("Update status")


class EmptyForm(FlaskForm):
    submit = SubmitField("Confirm")
