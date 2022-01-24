from rest_framework import serializers
from blog.models import Post

class PostSerializer(serializers.ModelSerializer):

    class Meta:
        model = Post
        fields = [f.name for f in Post._meta.get_fields()]