from db.init import get_db
import base64
import re

def sv_create(strings):
    return " ".join(map(str,strings))

def sv_to_list(sv_string):
    return sv_string.split()

def sv_append_unique(sv_string,strings):
    sv_list=sv_to_list(sv_string)
    for string in strings:
        if not string in sv_list:
            sv_list.append(str(string))

    return sv_create(sv_list)    

def sv_remove(sv_string,string):
    sv_list=sv_to_list(sv_string)
    sv_list.remove(string)

    return sv_create(sv_list)


def get_posts_by_tags(sv_tag_string,show_removed):

    db=get_db()
    
    if show_removed is None:
        show_removed=0

    if sv_tag_string:
        
        search_tags=sv_to_list(sv_tag_string)
        re_search=re.search("poster:(\S+)",sv_tag_string)

        if re_search:
            posts=db.execute("SELECT * FROM posts WHERE parent IS NULL AND removed <= ? AND poster = ? ORDER BY post_id DESC",[show_removed,re_search.group(1)]).fetchall()
            search_tags.remove(re_search.group())
        else:
            posts=db.execute("SELECT * FROM posts WHERE parent IS NULL AND removed <= ? ORDER BY post_id DESC",[show_removed]).fetchall()

        if "" in search_tags:
            search_tags.remove("")

        for tag in search_tags:

            _posts=[]
            for post in posts:
                post_tags=sv_to_list(post["sv_tags"]) 
                if tag in post_tags:
                    _posts.append(post)
                    
            posts=_posts
    else:
        posts=db.execute("SELECT * FROM posts WHERE parent IS NULL AND removed <= ? ORDER BY post_id DESC",[show_removed]).fetchall()

    return posts

def auth_request(header):

    if not header or header is None:
        return False

    header=str(base64.b64decode(header.encode("utf-8")))

    username, authenticator=str(header).split(":")
    username=username[2:]
    authenticator=authenticator[0:-1]

    db=get_db()
    user=db.execute("SELECT username,authenticator,banned FROM users WHERE username = ?",[username]).fetchone()

    if user["banned"]==1:
        return False

    if user is None:
        return False

    if str(user["authenticator"])!=authenticator:
        return False
    
    return True