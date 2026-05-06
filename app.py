from flask import Flask, flash, redirect, render_template_string, request, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SECRET_KEY'] = 'crud-demo-key'

app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///producto.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class Product(db.Model):
    __tablename__ = "Productos"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, nullable=False)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    
    def __repr__(self):
        return f"<Product id={self.id} name={self.name} price={self.price} stock={self.stock}>"


BASE_TEMPLATE = """
<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ title }}</title>
    <style>
        :root {
            color-scheme: light;
            --bg: #f4efe7;
            --panel: #fffdf9;
            --ink: #1f2933;
            --accent: #0f766e;
            --accent-dark: #115e59;
            --muted: #6b7280;
            --danger: #b42318;
            --border: #d7d0c5;
        }

        * { box-sizing: border-box; }

        body {
            margin: 0;
            font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif;
            background:
                radial-gradient(circle at top left, #d7efe8 0, transparent 28%),
                linear-gradient(180deg, #fbf7f1 0%, var(--bg) 100%);
            color: var(--ink);
        }

        .container {
            width: min(960px, calc(100% - 32px));
            margin: 40px auto;
        }

        .hero, .card {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 18px;
            box-shadow: 0 12px 35px rgba(31, 41, 51, 0.08);
        }

        .hero {
            padding: 28px;
            margin-bottom: 24px;
        }

        .title {
            margin: 0;
            font-size: clamp(1.8rem, 2vw + 1rem, 2.8rem);
        }

        .subtitle {
            color: var(--muted);
            margin: 10px 0 0;
        }

        .toolbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            margin-bottom: 18px;
        }

        .button {
            display: inline-block;
            text-decoration: none;
            background: var(--accent);
            color: white;
            padding: 10px 16px;
            border-radius: 999px;
            border: none;
            cursor: pointer;
            font-weight: 600;
        }

        .button:hover { background: var(--accent-dark); }

        .button.secondary {
            background: transparent;
            color: var(--accent-dark);
            border: 1px solid var(--border);
        }

        .button.danger {
            background: var(--danger);
        }

        .card {
            padding: 22px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th, td {
            padding: 14px 12px;
            border-bottom: 1px solid #ece5da;
            text-align: left;
        }

        th {
            color: var(--muted);
            font-size: 0.92rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        .empty {
            padding: 36px;
            text-align: center;
            color: var(--muted);
        }

        .form-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 16px;
        }

        label {
            display: block;
            font-weight: 600;
            margin-bottom: 6px;
        }

        input {
            width: 100%;
            padding: 11px 12px;
            border-radius: 12px;
            border: 1px solid var(--border);
            background: #fff;
        }

        .actions {
            display: flex;
            gap: 10px;
            margin-top: 22px;
            flex-wrap: wrap;
        }

        .flash {
            margin-bottom: 16px;
            padding: 14px 16px;
            border-radius: 12px;
            background: #ddf4f1;
            border: 1px solid #bce6e0;
            color: #0f5132;
        }

        @media (max-width: 700px) {
            .toolbar {
                flex-direction: column;
                align-items: stretch;
            }

            table, thead, tbody, th, td, tr {
                display: block;
            }

            thead { display: none; }

            tr {
                border: 1px solid #ece5da;
                border-radius: 14px;
                margin-bottom: 12px;
                padding: 8px;
            }

            td {
                border: none;
                padding: 8px;
            }
        }
    </style>
</head>
<body>
    <main class="container">
        <section class="hero">
            <h1 class="title">CRUD de productos</h1>
            <p class="subtitle">Interfaz pequeña en Flask + SQLAlchemy para crear, consultar, editar y eliminar registros.</p>
        </section>

        {% with messages = get_flashed_messages() %}
            {% if messages %}
                {% for message in messages %}
                    <div class="flash">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}

        {{ content | safe }}
    </main>
</body>
</html>
"""


def render_page(title, content, **context):
    rendered_content = render_template_string(content, **context)
    return render_template_string(BASE_TEMPLATE, title=title, content=rendered_content)


# Operacion 1: inicializar la base de datos y crear la tabla si no existe.
def init_db():
    with app.app_context():
        db.create_all()


def validate_product_form(form_data):
    name = form_data.get('name', '').strip()
    price_raw = form_data.get('price', '').strip()
    stock_raw = form_data.get('stock', '').strip()

    if not name:
        raise ValueError('El nombre es obligatorio.')

    try:
        price = float(price_raw)
    except ValueError as exc:
        raise ValueError('El precio debe ser numerico.') from exc

    try:
        stock = int(stock_raw)
    except ValueError as exc:
        raise ValueError('El stock debe ser un entero.') from exc

    if price < 0 or stock < 0:
        raise ValueError('Precio y stock deben ser mayores o iguales a cero.')

    return name, price, stock


# Operacion 2: consultar y listar todos los productos registrados.
@app.route('/')
def index():
    products = Product.query.order_by(Product.id.asc()).all()
    content = """
    <section class="toolbar">
        <div>
            <h2 style="margin:0;">Listado</h2>
            <p class="subtitle">Administra tus productos desde una sola pantalla.</p>
        </div>
        <a class="button" href="{{ url_for('create_product') }}">Nuevo producto</a>
    </section>
    <section class="card">
        {% if products %}
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Nombre</th>
                        <th>Precio</th>
                        <th>Stock</th>
                        <th>Acciones</th>
                    </tr>
                </thead>
                <tbody>
                    {% for product in products %}
                        <tr>
                            <td>{{ product.id }}</td>
                            <td>{{ product.name }}</td>
                            <td>{{ '%.2f' | format(product.price) }}</td>
                            <td>{{ product.stock }}</td>
                            <td class="actions">
                                <a class="button secondary" href="{{ url_for('edit_product', product_id=product.id) }}">Editar</a>
                                <form action="{{ url_for('delete_product', product_id=product.id) }}" method="post">
                                    <button class="button danger" type="submit">Eliminar</button>
                                </form>
                            </td>
                        </tr>
                    {% endfor %}
                </tbody>
            </table>
        {% else %}
            <div class="empty">
                No hay productos cargados. Usa el boton de alta para crear el primero.
            </div>
        {% endif %}
    </section>
    """
    return render_page('CRUD de productos', content, products=products)


# Operacion 3: crear un nuevo producto desde el formulario.
@app.route('/create', methods=['GET', 'POST'])
def create_product():
    if request.method == 'POST':
        try:
            name, price, stock = validate_product_form(request.form)
            db.session.add(Product(name=name, price=price, stock=stock))
            db.session.commit()
            flash('Producto creado correctamente.')
            return redirect(url_for('index'))
        except ValueError as error:
            flash(str(error))

    return render_product_form('Nuevo producto', 'Guardar', None)


# Operacion 4: actualizar un producto existente.
@app.route('/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)

    if request.method == 'POST':
        try:
            name, price, stock = validate_product_form(request.form)
            product.name = name
            product.price = price
            product.stock = stock
            db.session.commit()
            flash('Producto actualizado correctamente.')
            return redirect(url_for('index'))
        except ValueError as error:
            flash(str(error))

    return render_product_form('Editar producto', 'Actualizar', product)


# Operacion 5: eliminar un producto de la base de datos.
@app.route('/delete/<int:product_id>', methods=['POST'])
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash('Producto eliminado correctamente.')
    return redirect(url_for('index'))


def render_product_form(title, submit_label, product):
    content = """
    <section class="card">
        <h2 style="margin-top:0;">{{ heading }}</h2>
        <form method="post">
            <div class="form-grid">
                <div>
                    <label for="name">Nombre</label>
                    <input id="name" name="name" type="text" value="{{ product.name if product else request.form.get('name', '') }}" required>
                </div>
                <div>
                    <label for="price">Precio</label>
                    <input id="price" name="price" type="number" step="0.01" min="0" value="{{ product.price if product else request.form.get('price', '') }}" required>
                </div>
                <div>
                    <label for="stock">Stock</label>
                    <input id="stock" name="stock" type="number" min="0" value="{{ product.stock if product else request.form.get('stock', '') }}" required>
                </div>
            </div>
            <div class="actions">
                <button class="button" type="submit">{{ submit_label }}</button>
                <a class="button secondary" href="{{ url_for('index') }}">Volver</a>
            </div>
        </form>
    </section>
    """
    return render_page(title, content, heading=title, submit_label=submit_label, product=product)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
