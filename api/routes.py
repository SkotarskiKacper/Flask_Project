from flask import Blueprint, request, abort, jsonify
from helpers import auth_request, get_posts_by_tags, sv_append_unique, sv_to_list
from db.init import get_db

import base64

api=Blueprint("api",__name__)

@api.route('/posts',methods=["GET"])
def api_posts():
    
    authenticator=request.headers.get("authenticator")
    search_string=request.args.get("tags")

    if not auth_request(authenticator):
        abort(401,description="authentication failed")

    db=get_db()

    posts=get_posts_by_tags(search_string,False)

    if posts is None or len(posts)==0:
        abort(404,description="no posts found")

    return jsonify([dict(post) for post in posts]),201

@api.route('/posts',methods=["POST"])
def api_create_post():
    
    authenticator=request.headers.get("authenticator")
    data = request.get_json()

    auth=str(base64.b64decode(authenticator.encode("utf-8")))
    username, _a=str(auth).split(":")
    username=username[2:]

    db=get_db()
    user=db.execute("SELECT username, user_id FROM users WHERE username = ?",[username]).fetchone()

    if not auth_request(authenticator):
        abort(401,description="authentication failed")

    if not data:
        abort(400, description="Missing JSON")

    if not "content" in data:
        abort(400, description="Missing content")

    if not "title" in data:
        abort(400, description="Missing title")

    db.execute("INSERT INTO posts(content,title,sv_tags,poster,poster_id) VALUES (?,?,?,?,?)",[data["content"],data["title"],data["sv_tags"],user["username"],user["user_id"]])
    db.commit()

    return "post created succesfully",201

@api.route('/posts',methods=["DELETE"])
def api_delete_post():
    
    authenticator=request.headers.get("authenticator")
    post_id=request.args.get("id")

    if not auth_request(authenticator):
        abort(401,description="authentication failed")

    if not post_id:
        abort(400,description="No post_id")

    auth=str(base64.b64decode(authenticator.encode("utf-8")))
    username, _a=str(auth).split(":")
    username=username[2:]

    db=get_db()
    post=db.execute("SELECT poster FROM posts WHERE post_id = ?",[post_id]).fetchone()

    if post is None:
        abort(404,description="Post not found")

    if post["poster"]!=username:
        abort(403,description="forbidden, you do not own this post")

    if post["removed"]==1:
        abort(403,description="forbidden, post is removed")

    db.execute("UPDATE posts SET removed = 1 WHERE post_id = ?",[post_id])
    db.commit()

    return "post removed",201

@api.route('/posts',methods=["PUT","PATCH"])
def api_edit_post():

    authenticator=request.headers.get("authenticator")
    post_id=request.args.get("id")
    data = request.get_json()

    if data is None:
        abort(400,description="no json")

    if not auth_request(authenticator):
        abort(401,description="authentication failed")

    if not post_id:
        abort(400,description="No post_id")

    auth=str(base64.b64decode(authenticator.encode("utf-8")))
    username, _a=str(auth).split(":")
    username=username[2:]

    db=get_db()
    post=db.execute("SELECT poster, parent FROM posts WHERE post_id = ?",[post_id]).fetchone()

    if post is None:
        abort(404,description="Post not found")

    if post["poster"]!=username:
        abort(403,description="forbidden, you do not own this post")

    post=dict(post)
    new_title=None
    new_tags=None
    new_content=data.get("content")
    
    if post.get("parent") is None:
        new_title=data.get("title")
        new_tags=data.get("tags")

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

    if new_tags is not None:
        db.execute("UPDATE posts SET sv_tags = ? WHERE post_id = ? ",[sv_new_tags,post_id])

    db.commit()
    return "changes to the post saved",201

@api.route('/tags',methods=["GET"])
def api_get_tags():

    authenticator=request.headers.get("authenticator")

    if not auth_request(authenticator):
        abort(401,description="authentication failed")

    db=get_db()
    tags=db.execute("SELECT * FROM tags").fetchall()

    return jsonify([tag["name"] for tag in tags]),201

@api.route('/users',methods=["GET"])
def api_get_users():

    authenticator=request.headers.get("authenticator")

    if not auth_request(authenticator):
        abort(401,description="authentication failed")

    db=get_db()
    users=db.execute("SELECT username, user_id, joined_at, banned FROM users").fetchall()

    return jsonify([dict(user) for user in users]),201