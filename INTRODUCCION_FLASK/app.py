#importamos libreria de flask
from flask import Flask, redirect, render_template, request, url_for, session, flash

#Importar la libreria de MYSQL para flask
from flask_mysqldb import MySQL

#Importar librerias para generar un hash y para 
# comprobar que el hash coincida con la contraseña
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True

#configuracion de la conexion
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'flaskdb'
app.secret_key = 'mysecretkey'

mysql = MySQL(app)


@app.route("/")
def home():
    return render_template("login.html")


@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nombre = request.form["nombre"]
        apellido_p = request.form["apellido_p"]
        apellido_m = request.form["apellido_m"]
        correo = request.form["correo"]
        # Contraseña escrita por el usuario
        password_plano = request.form.get("password_hash") or request.form.get("password")
        id_rol = request.form.get("id_rol", 1)

        # Generamos el hash a partir de la contraseña plana
        hash_seguro = generate_password_hash(password_plano)
        
        print("\n--- NUEVO REGISTRO ---")
        print(f"Correo: {correo}")
        print(f"Contraseña original: {password_plano}")
        print(f"Hash generado: {hash_seguro}")
        print("-----------------------\n")

        cursor = mysql.connection.cursor()

        # Comprobar si el correo ya existe
        cursor.execute(
            "SELECT id FROM usuarios WHERE correo = %s",
            (correo,)
        )

        if cursor.fetchone():
            print("El correo ya existe en la base de datos.")
            cursor.close()
            return render_template("registro.html", error="El correo ya está registrado")

        # Guardar el usuario con su contraseña encriptada (hash_seguro)
        cursor.execute(
            """INSERT INTO usuarios
            (nombre, apellido_p, apellido_m, correo, password_hash, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                nombre,
                apellido_p,
                apellido_m,
                correo,
                hash_seguro,
                id_rol
            )
        )
        mysql.connection.commit()
        cursor.close()
        print("Usuario registrado con éxito en la base de datos.")

        return redirect(url_for("login"))

    return render_template("registro.html")


#ruta de login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        correo = request.form.get("correo") or request.form.get("Correo")
        password = request.form.get("password_hash") or request.form.get("password")
        
        cursor = mysql.connection.cursor()
        
        sql = """
        SELECT
            usuarios.id,
            usuarios.nombre,
            usuarios.apellido_p,
            usuarios.apellido_m,
            usuarios.correo,
            usuarios.password_hash,
            roles.nombre
        FROM usuarios
        INNER JOIN roles
            ON usuarios.id_rol = roles.id_rol
        WHERE usuarios.correo = %s
        """
      
        cursor.execute(sql, (correo,))
        usuario = cursor.fetchone()
        cursor.close()
        
        if usuario and check_password_hash(usuario[5], password):
            session["id_usuario"] = usuario[0]
            session["nombre"] = usuario[1]
            session["rol"] = str(usuario[6]).strip().lower()
            
            # Comparamos el rol en minúsculas para evitar problemas de mayúsculas
            if "admin" in session["rol"]:
                return redirect(url_for("admin"))
            
            return redirect(url_for("usuario"))
            
        return render_template("login.html", error="Correo o contraseña incorrectos")

    return render_template("login.html")


# PANEL DE ADMINISTRADOR
@app.route("/admin")
def admin():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if "admin" not in str(session.get("rol", "")).lower():
        return "Acceso denegado", 403

    # CONSULTAR TODOS LOS USUARIOS
    con = mysql.connection.cursor()

    con.execute("""
        SELECT usuarios.id,
               usuarios.nombre,
               usuarios.apellido_p,
               usuarios.apellido_m,
               usuarios.correo,
               roles.nombre
        FROM usuarios
        INNER JOIN roles
        ON usuarios.id_rol = roles.id_rol
    """)

    conUsuarios = con.fetchall()
    con.close()

    return render_template(
        "administrador.html",
        nombre=session["nombre"],
        listUsers=conUsuarios
    )


@app.route("/eliminar_usuario/<int:id>", methods=["POST"])
def eliminar_usuario(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if "admin" not in str(session.get("rol", "")).lower():
        return "Acceso denegado", 403

    if id == session.get("id_usuario"):
        flash("No puedes eliminar tu propio usuario activo.")
        return redirect(url_for("admin"))

    con = mysql.connection.cursor()
    con.execute("DELETE FROM usuarios WHERE id = %s", (id,))
    mysql.connection.commit()
    con.close()

    flash("Usuario eliminado correctamente.")
    return redirect(url_for("admin"))


@app.route("/editar_usuario/<int:id>", methods=["POST"])
def editar_usuario(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if "admin" not in str(session.get("rol", "")).lower():
        return "Acceso denegado", 403

    nueva_password = request.form.get("password", "").strip()

    if not nueva_password:
        flash("Debes ingresar una nueva contraseña.")
        return redirect(url_for("admin"))

    hash_seguro = generate_password_hash(nueva_password)

    con = mysql.connection.cursor()
    con.execute(
        "UPDATE usuarios SET password_hash = %s WHERE id = %s",
        (hash_seguro, id)
    )
    mysql.connection.commit()
    con.close()

    flash("Contraseña actualizada correctamente.")
    return redirect(url_for("admin"))
    

#ruta de usuario (Sistema de Autos - Uniautos)
@app.route("/usuario", methods=["GET", "POST"])
def usuario():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    if request.method == "POST":
        id_auto = request.form.get("id")
        nombre = request.form.get("nombre")
        modelo = request.form.get("modelo")
        color = request.form.get("color")
        ano = request.form.get("ano")

        if id_auto and id_auto.strip():
            cursor.execute(
                "INSERT INTO uniautos.autos (id, nombre, modelo, color, ano) VALUES (%s, %s, %s, %s, %s)",
                (id_auto, nombre, modelo, color, ano)
            )
        else:
            cursor.execute(
                "INSERT INTO uniautos.autos (nombre, modelo, color, ano) VALUES (%s, %s, %s, %s)",
                (nombre, modelo, color, ano)
            )

        mysql.connection.commit()
        cursor.close()
        flash("Auto registrado correctamente.")
        return redirect(url_for("usuario"))

    cursor.execute("SELECT * FROM uniautos.autos")
    autos = cursor.fetchall()
    cursor.close()

    return render_template("usuarios.html", nombre=session.get("nombre"), autos=autos)


@app.route("/editar_auto/<id>", methods=["GET", "POST"])
def editar_auto(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    if request.method == "POST":
        nombre = request.form.get("nombre")
        modelo = request.form.get("modelo")
        color = request.form.get("color")
        ano = request.form.get("ano")

        cursor.execute(
            "UPDATE uniautos.autos SET nombre = %s, modelo = %s, color = %s, ano = %s WHERE id = %s",
            (nombre, modelo, color, ano, id)
        )
        mysql.connection.commit()
        cursor.close()
        flash("Auto actualizado correctamente.")
        return redirect(url_for("usuario"))

    cursor.execute("SELECT * FROM uniautos.autos WHERE id = %s", (id,))
    auto = cursor.fetchone()
    cursor.close()

    if not auto:
        return redirect(url_for("usuario"))

    return render_template("editar_auto.html", auto=auto)


@app.route("/eliminar_auto/<id>", methods=["GET", "POST"])
def eliminar_auto(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    if request.method == "POST":
        cursor.execute("DELETE FROM uniautos.autos WHERE id = %s", (id,))
        mysql.connection.commit()
        cursor.close()
        flash("Auto eliminado correctamente.")
        return redirect(url_for("usuario"))

    cursor.execute("SELECT * FROM uniautos.autos WHERE id = %s", (id,))
    auto = cursor.fetchone()
    cursor.close()

    if not auto:
        return redirect(url_for("usuario"))

    return render_template("eliminar_auto.html", auto=auto)


#ruta de logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))  


if __name__ == '__main__':
    app.run(port=5000, debug=True)
