from flask import Blueprint, session, redirect, url_for, render_template, abort, request, flash
from helpers import get_posts_by_tags, sv_to_list, sv_append_unique
from db.init import get_db

import base64
import requests

web=Blueprint("web",__name__)

@web.route('/')
def index():

    #from zenQuotes
    
    db=get_db()
    post=db.execute("SELECT * FROM posts WHERE parent IS NULL AND removed = 0 ORDER BY post_id DESC").fetchone()
    error=None

    try:
        response=requests.get("https://zenquotes.io/api/today")
    
        if response.status_code == 200 or response.status_code == 201:
            quote=response.json()[0]
            return render_template("index.html",post=post,quote=quote,error=None)
        elif response.status_code==500:
            error="server error"
        else:
            response.raise_for_status()

    except requests.exceptions.HTTPError as error:
        error=f"HTTP error:{error}"
    except requests.exceptions.ConnectionError as conn_err:
        error=f"connection error: {conn_err}"
    except requests.exceptions.Timeout as timeout_err:
        error=f"timeout: {timeout_err}"
    
    return render_template("index.html",post=post,error=error)

@web.route('/about')
def about():
    return render_template("about.html")

@web.route('/account')
def account():
    if session.get("username") is None:
        return redirect(url_for("web.login"))
    
    db=get_db()
    user=db.execute("SELECT username, authenticator FROM users WHERE username = ?",[session["username"]]).fetchone()

    authenticator=str(base64.b64encode((str(user["username"])+":"+str(user["authenticator"])).encode("utf-8")))
    authenticator=authenticator[2:-1]

    return render_template("account.html",authenticator=authenticator,username=user["username"])

@web.route('/users')
def users():

    db=get_db()
    users=db.execute("SELECT username, user_id FROM users ORDER BY user_id DESC").fetchall()
    return render_template("users.html",users=users)

@web.route('/tags')
def tags():
    
    db=get_db()
    tags=db.execute("SELECT * FROM tags").fetchall()
    return render_template("tags.html",tags=tags)

@web.route('/users/<int:user_id>',methods=['GET'])
def user(user_id):

    db=get_db()
    user=db.execute("SELECT username, user_id, joined_at, banned FROM users where user_id = ?",[user_id]).fetchone()

    if user is None:
        abort(404,description="user not found")

    return render_template("user.html",user=user)


@web.route('/posts',methods=["GET"])
def posts():
    
    db=get_db()

    search_string=request.args.get("search")
    show_removed=request.args.get("show_removed")

    posts=get_posts_by_tags(search_string,show_removed)

    if show_removed is None:
        show_removed=False
    else:
        show_removed=True

    if search_string is None:
        search_string=""

    return render_template("posts.html",posts=posts,search_query=search_string,show_removed=show_removed)

@web.route('/posts/<int:post_id>', methods=['GET'])
def post(post_id):
    return_post=None
    
    db=get_db()
    return_post=db.execute("SELECT * FROM posts WHERE post_id = ?",[post_id]).fetchone()
    comments=db.execute("SELECT * FROM posts WHERE parent = ?",[post_id]).fetchall()

    if return_post["parent"] is not None:
        return redirect(url_for("web.post",post_id=return_post["parent"]))

    tags=sv_to_list(return_post["sv_tags"])
    if "" in tags:
        tags.remove("")

    if return_post is None:
        abort(404,description="post not found")

    return render_template("post.html",post=return_post,comments=comments,tags=tags)

@web.route('/upload',methods=["GET","POST"])
def upload():
    if session.get("username") is None:
        return redirect(url_for("web.login"))
    
    if request.method=="POST":
        
        db=get_db()

        sv_string=None

        title=request.form.get("title")
        content=request.form.get("content")
        tag_string=request.form.get("tags")

        if tag_string is not None:
            tags=sv_to_list(tag_string)
            if "" in tags:
                tags.remove("")
            sv_string=sv_append_unique("",tags)
            table_tags=db.execute("SELECT name FROM tags").fetchall()
            existing_tags=[]
            for table_tag in table_tags:
                existing_tags.append(table_tag["name"])
            
            difference=list(set(tags)-set(existing_tags))
            new_tags=[[diff] for diff in difference]
            db.executemany('INSERT INTO tags(name) VALUES (?)', new_tags)
            db.commit()

        if len(title)==0 or title is None:
            flash("no title entered")
            return render_template("upload.html")
        
        if len(content)==0 or content is None:
            flash("no content entered")
            return render_template("upload.html")

        db.execute("INSERT INTO posts(title,poster,poster_id,content,sv_tags) VALUES (?, ?, ?, ?, ?)",[title,session["username"],session["user_id"],content,sv_string])
        db.commit()

        flash("post created")
        return redirect(url_for("web.posts"))

    return render_template("upload.html")

@web.route('/comment/<int:post_id>',methods=["GET","POST"])
def comment(post_id):
    if request.method=="POST":
        
        db=get_db()
        parent_post=db.execute("SELECT * FROM posts WHERE post_id = ?",[post_id]).fetchone()
        if parent_post is None:
            abort(404,description="post not found")

        content=request.form.get("content")
        if len(content)==0 or content is None:
            flash("no content entered")
            return redirect(url_for("web.post",post_id=post_id))

        if session.get("username") is None:
            abort(403,description="forbidden")

        db.execute("INSERT INTO posts(poster,poster_id,content,parent) VALUES (?,?,?,?)",[session["username"],session["user_id"],content,post_id])
        db.commit()

        flash("comment created")
        return redirect(url_for("web.post",post_id=post_id))

    return render_template("comment.html",post_id=post_id)

@web.route('/edit/<int:post_id>',methods=["GET","POST"])
def edit(post_id):
    if request.method=="POST":

        #check if user own the post
        db=get_db()
        post=db.execute("SELECT poster_id, removed FROM posts WHERE post_id = ?",[post_id]).fetchone()
        if post is None:
            abort(404,description="post not found")
        
        if post["poster_id"]!=session["user_id"] or post["removed"]:
            abort(403,description="forbidden")

        new_content=request.form.get("content")
        new_title=request.form.get("title")
        new_tags=request.form.get("tags")

        sv_new_tags=None
        if new_tags is not None:
            tags=sv_to_list(new_tags)
            if "" in tags:
                tags.remove("")
            sv_new_tags=sv_append_unique("",tags)
            table_tags=db.execute("SELECT name FROM tags").fetchall()
            existing_tags=[]
            for table_tag in table_tags:
                existing_tags.append(table_tag["name"])
            
            difference=list(set(tags)-set(existing_tags))
            new_tags_table=[[diff] for diff in difference]
            db.executemany('INSERT INTO tags(name) VALUES (?)', new_tags_table)

        
        if new_title is not None:
            db.execute("UPDATE posts SET title = ? WHERE post_id = ? ",[new_title,post_id])

        if new_content is not None:
            db.execute("UPDATE posts SET content = ? WHERE post_id = ? ",[new_content,post_id])

        if sv_new_tags is not None:
            db.execute("UPDATE posts SET sv_tags = ? WHERE post_id = ? ",[sv_new_tags,post_id])

        db.commit()
        flash("post edited")
        return redirect(url_for("web.post",post_id=post_id))
    
    db=get_db()
    post=db.execute("SELECT * FROM posts WHERE post_id = ?",[post_id]).fetchone()
    
    if "is_comment" in request.args.keys():
        return render_template("edit.html",post_id=post_id,is_comment=request.args["is_comment"],post=post)
    return render_template("edit.html",post_id=post_id,is_comment=True,post=post)

@web.route('/delete/<int:post_id>',methods=["GET","POST"])
def delete(post_id):
    if request.method=="POST":

        #check if user own the post
        db=get_db()
        post=db.execute("SELECT poster_id, removed, parent FROM posts WHERE post_id = ?",[post_id]).fetchone()
        if post is None:
            abort(404,description="post not found")
        
        if post["poster_id"]!=session["user_id"] or post["removed"]:
            abort(403,description="forbidden")

        db.execute("UPDATE posts SET removed = 1 WHERE post_id = ?",[post_id])
        db.commit()
        flash("post deleted")
        if request.args.get("is_comment")==True:
            return redirect(url_for("web.post",post_id=post["parent"]))
        return redirect(url_for("web.post",post_id=post_id))
    
    return render_template("delete.html",post_id=post_id)

@web.route('/login',methods=["GET","POST"])
def login():
    if session.get("username") is not None:
        return redirect(url_for("web.account"))
    
    if request.method=="POST":
        
        username=request.form.get("username")
        password=request.form.get("password")
        
        if len(username)==0 or username is None:
            flash("no username entered")
            return render_template("login.html")
        
        if len(password)==0 or password is None:
            flash("no password entered")
            return render_template("login.html")

        db=get_db()
        user=db.execute("SELECT username, authenticator, user_id FROM users WHERE username = ?",[username]).fetchone()
        if user is None:
            flash("user with such username does not exists")
            return render_template("login.html")

        auth=base64.b64encode((username+":"+password).encode("utf-8"))
        if user["authenticator"]==auth:
            session["username"]=username
            session["user_id"]=user["user_id"]
            flash(f"logged in as {username}")
            return redirect(url_for("web.index"))
        else:
            flash("incorrect password")
            return render_template("login.html")

    return render_template("login.html")

@web.route('/register',methods=["POST"])
def register():
    if session.get("username") is not None:
        return redirect(url_for("web.account"))

    username=request.form.get("username")
    password=request.form.get("password")
    password2=request.form.get("password2")

    if ":" in username:
        flash("username cannot contain the ':' character")
        return render_template("login.html")

    if password!=password2:
        flash("passwords do not match")
        return render_template("login.html")

    if len(password)<=8:
        flash("password must be at least 8 characters long")
        return render_template("login.html")

    db=get_db()
    user=db.execute("SELECT username FROM users WHERE username = ?",[username]).fetchone()
    
    if user is not None:
        flash("user with such username already exists")
        return render_template("login.html")

    db.execute("INSERT INTO users(username, authenticator) VALUES (?, ?)",[username,base64.b64encode((username+":"+password).encode("utf-8"))])
    db.commit()
    
    user=db.execute("SELECT user_id FROM users WHERE username = ?",[username]).fetchone()

    flash("registered succesfully")
    session["username"]=username
    session["user_id"]=user["user_id"]
    return redirect(url_for("web.index"))

@web.route('/logout',methods=["POST"])
def logout():
    if session.get("username") is None:
        return redirect(url_for("web.login"))
    
    session.pop("username","user_id")
    return redirect(url_for("web.index"))