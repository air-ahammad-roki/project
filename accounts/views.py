from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render, redirect
from django.core.paginator import Paginator
from django.db.models import Q
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import(
    Blog,
    Category,
    Like,
    Comment,
)
from drf_spectacular.utils import (
    extend_schema,
    OpenApiResponse
)

from .serializers import(
    RegisterSerializer,
    CategorySerializer,
    LoginSerializer,
    BlogSerializer,
    LikeSerializer,
    CommentSerializer,
)
# Create your views here.
@extend_schema(
    tags=['Register'],
    summary="Register a new user.",
    request=RegisterSerializer,
    responses=RegisterSerializer,
)

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        
        return Response({
            'message':'Registration Successfull.',
            'user':serializer.data}, 
            status=status.HTTP_201_CREATED
        )
        
    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )
    
@extend_schema(
    exclude=True,
    tags=['Login'],
    summary="Log in a new user.",
    request=LoginSerializer,
    responses={
        200:LoginSerializer,
        201:OpenApiResponse(description='created'),
        400:OpenApiResponse(description='Bad Request.'),
        401:OpenApiResponse(description='Unauthorized.')
    }
)

@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        password = serializer.validated_data['password']
        
        user = authenticate(
            request,
            username=email,
            password=password
        )
        if user is not None:
         refresh = RefreshToken.for_user(user)

         return Response({
                'message': 'Login successful',
                'refresh': str(refresh),
                'access': str(refresh.access_token),
        })
         
        return Response({'error':'Invalid Email Or Password'},status=status.HTTP_401_UNAUTHORIZED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['Categories'], summary='List blog categories', responses=CategorySerializer(many=True))
@api_view(['GET'])
@permission_classes([AllowAny])
def category_list(request):
    return Response(CategorySerializer(Category.objects.all(), many=True).data)


# Show All Blogs
def blog_list(request):
    blogs = Blog.objects.select_related('user', 'category').all()
    search = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '').strip()
    if search:
        blogs = blogs.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(user__username__icontains=search)
        )
    if category_id:
        blogs = blogs.filter(category_id=category_id) if category_id.isdigit() else blogs.none()
    page_obj = Paginator(blogs, 10).get_page(request.GET.get('page'))
    return render(request, 'accounts/blog_list.html', {
        'blogs': page_obj,
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'selected_category': category_id,
        'search': search,
    })


# Create Blog
@login_required
def blog_create_page(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        category_id = request.POST.get('category')
        category = get_object_or_404(Category, pk=category_id) if category_id else None

        Blog.objects.create(
            user=request.user,
            title=title,
            description=description,
            category=category,
        )

        return redirect('blog_list')

    return render(request, 'accounts/blog_create.html', {
        'categories': Category.objects.all(),
    })



# Show blog
def blog_list_id(request, pk):
    blog = get_object_or_404(Blog, pk=pk)

    return render(request, 'accounts/blog_detail.html', {
        'blog': blog,
        'categories': Category.objects.all(),
    })

# Update blog
@login_required
def blog_update_page(request, pk):
    blog = get_object_or_404(
        Blog,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        blog.title = request.POST.get('title')
        blog.description = request.POST.get('description')
        category_id = request.POST.get('category')
        blog.category = get_object_or_404(Category, pk=category_id) if category_id else None
        blog.save()

        return redirect('blog_list')

    return render(request, 'accounts/blog_detail.html', {
        'blog': blog,
        'categories': Category.objects.all(),
    })


# Delete Blog
@login_required
def blog_delete_page(request, pk):
    blog = get_object_or_404(
        Blog,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        blog.delete()

    return redirect('blog_list')


#====================
# Blog Api
#====================

@extend_schema(
    tags=['Blogs'],
    summary='create Blog',
    description=('Retrieve all blog or New blog'),
    request=BlogSerializer,
    responses={
        200:OpenApiResponse(description='Paginated results: count, next, previous, and results'),
        201:OpenApiResponse(description='Added Successfully,.'),
        400:OpenApiResponse(description='Validation Error')
    },
)
@extend_schema(methods=['GET'], operation_id='blogs_list')
@extend_schema(methods=['POST'], operation_id='blogs_create')

@api_view(['GET','POST'])
@permission_classes([AllowAny])
def blog_list_create(request):
    if request.method == 'GET':
        blogs = Blog.objects.select_related('user', 'category').all()
        search = request.query_params.get('search', '').strip()
        category_id = request.query_params.get('category')
        if search:
            blogs = blogs.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(user__username__icontains=search)
            )
        if category_id:
            if not category_id.isdigit():
                return Response(
                    {'category': 'Use a numeric category ID.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            blogs = blogs.filter(category_id=category_id)
        paginator = PageNumberPagination()
        paginator.page_size = 10
        page = paginator.paginate_queryset(blogs, request)
        serializer = BlogSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
    
    if not request.user.is_authenticated:
        return Response(
            {'message':'Authentication Required'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    serializer = BlogSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(user=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['Blogs'],
    summary='Retrieve update or delete blog',
    description='Retrieve Update or delete using ID.',
    request=BlogSerializer,
    responses={
        200:BlogSerializer,
        204:OpenApiResponse(description='Blog Deleted Successfully'),
        400:OpenApiResponse(description='Validation Error'),
        404:OpenApiResponse(description='Blog Not Found')
    },
)
@extend_schema(methods=['GET'], operation_id='blog_retrieve')

@api_view(['GET','PUT','PATCH','DELETE'])
@permission_classes([AllowAny])
def blog_detail(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    
    if request.method == 'GET':
        serializer = BlogSerializer(blog)
        return Response(serializer.data)

    if not request.user.is_authenticated:
        return Response(
            {'message': 'Authentication Required'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    if blog.user_id != request.user.id:
        return Response(
            {'message': 'Only the blog owner can modify this blog.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    elif request.method in ['PUT','PATCH']:
        if request.method == 'PATCH':
            serializer = BlogSerializer(
                blog,
                data=request.data,
                partial=True
                )
        else: 
            serializer = BlogSerializer(
                blog,
                data=request.data
                )
            
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    elif request.method == 'DELETE':
        blog.delete()
        return Response({'message':'Blog Deleted Succesfully.'},status=status.HTTP_204_NO_CONTENT)
    
#===================
# Like Comment API
#===================

@extend_schema(
    tags=['Like'],
    summary='Like or Unlike Blog',
    request=LikeSerializer,
    responses={
        201:OpenApiResponse(description='Liked Succesfully.'),
        200:OpenApiResponse(description='Success.'),
        400:OpenApiResponse(description='Bad Request'),
        404:OpenApiResponse(description='Not Found.')
    }
)
@api_view(['POST','DELETE'])
@permission_classes([IsAuthenticated])
def blog_like(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    
    if request.method == 'POST':
        like, created = Like.objects.get_or_create(
            user = request.user,
            blog = blog
        )
        if created:
            return Response(
                {'message': 'Liked Successfully.'},
                status=status.HTTP_201_CREATED
            )
        return Response(
            {'message':'Already Liked.'},
            status=status.HTTP_200_OK
        )
    like = Like.objects.filter(
        user = request.user,
        blog = blog
    )
    if like.exists():
        like.delete()
        return Response(
            {'message':'Unliked Successfully.'},
            status=status.HTTP_200_OK
        )
    return Response(
        {'message':'you have not like this blog.'},
        status=status.HTTP_400_BAD_REQUEST
    )

@extend_schema(
    tags=['Comments'],
    summary='Retrieve, Create or Delete Blog Comments',
    request=CommentSerializer,
    responses={
        200: OpenApiResponse(description='Success'),
        201: CommentSerializer,
        400: OpenApiResponse(description='Validation Error'),
        401: OpenApiResponse(description='Authentication Required'),
        404: OpenApiResponse(description='Comment or Blog Not Found')
    }
) 
    
@api_view(['GET','POST','PATCH','DELETE'])
@permission_classes([AllowAny])
def blog_comment(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    
    if request.method == 'GET':
        comments = Comment.objects.filter(blog=blog)
        serializer = CommentSerializer(
            comments,
            many=True
        )
        return Response(serializer.data)
    if not request.user.is_authenticated:
        return Response(
            {'message':'Authentication Required'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    elif request.method == 'POST':
        serializer = CommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, blog=blog)
    
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )
    elif request.method == 'PATCH':
        comment = get_object_or_404(
            Comment,
            id=request.data.get('comment_id'),
            blog = blog,
            user=request.user     
        )
        serializer = CommentSerializer(
            comment,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )
        
    elif request.method == 'DELETE':
        comment = get_object_or_404(
            Comment,
            id = request.data.get('comment_id'),
            blog = blog,
            user = request.user
        )
        comment.delete()
        return Response(
            {'message':'Comment Deleted Successfully.'},
            status=status.HTTP_200_OK
        )
