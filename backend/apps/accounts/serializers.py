from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import Child

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True, min_length=8, style={"input_type": "password"}
    )

    class Meta:
        model = User
        fields = ("email", "password", "first_name", "last_name")

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "credits", "created_at")
        read_only_fields = ("id", "credits", "created_at")


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data


class ChildSerializer(serializers.ModelSerializer):
    class Meta:
        model = Child
        fields = ("id", "name", "created_at")
        read_only_fields = ("id", "created_at")

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Le prénom est requis.")
        return name


class ContactSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    email = serializers.EmailField()
    subject = serializers.CharField(max_length=200)
    message = serializers.CharField()

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Le nom est requis.")
        return name

    def validate_subject(self, value):
        subject = value.strip()
        if not subject:
            raise serializers.ValidationError("Le sujet est requis.")
        return subject

    def validate_message(self, value):
        message = value.strip()
        if not message:
            raise serializers.ValidationError("Le message est requis.")
        return message


class RefreshTokenSerializer(serializers.Serializer):
    refresh = serializers.CharField()
