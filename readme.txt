
    The Hell Forum
    Created by:
        Kacper Skotarski (PajongSzpjeg)

    uses Zenquotes API
    https://zenquotes.io/

ABOUT PAGE CONTENT:

About

    Hell Forum is a forum.
    As long as you dont post anything illegal, or cause harm ur free to do as thou wilt.

Searching posts by tags

    Hell Forum has a tag system.
    Posts can be searched by tags using the search bar on the "posts" page.
    Tags are to be separated by spaces, so for tags that are two words or longer, use "_".
    To search for posts by username, use "poster:username".
    
    Example: 
        "asking_for_advice computer technical poster:Xx_us3r_1337_xX"

    This will return Xx_us3r_1337_xX's posts that have tags: asking_for_advice, computer, technical.

    While you can create new tags when uploading or editing a post, it is encouraged to check for similar tags in the "tags" page.

API

    To pass authentication you need to provide your API authenticator in the "authenticator" header.
    You can find your API authenticator on your account page.
    
    All API endpoints have a /api prefix.

    Endpoints:

        /posts

            GET: return posts

                The "tags" parameter can be used to search posts by tags. 
                It functions identically to the search bar on the "Posts" page.
                Cannot return removed posts.

            POST: create post

                Pass post data in a JSON object:

                {
                "title": "post title", 
                "content": "post content", 
                "sv_tags": "tag another_tag"
                }

            PUT/PATCH: edit post

                You can only edit your posts and comments.
                You can only edit posts and comments that were not removed.
                Pass post id as the "id" parameter.
                Pass post data in a JSON object:
                
                {
                "title": "new title", 
                "content": "new content", 
                "tags": "new_tag another_new_tag"
                }

                Skip a key-value pair to make no changes.
                "tags" and "title" will be skipped when editing comments.

            DELETE: delete post

                Pass post id as the "id" parameter.

                You can only delete your posts and comments.

        /users

            GET: returns users

        /tags

            GET: returns tags.