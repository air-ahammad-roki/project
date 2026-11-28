from django.urls import Resolver404, resolve, reverse
from rest_framework.test import APITestCase

from .models import Blog, Category, Comment, CustomUser


class BlogFeatureTests(APITestCase):
    def setUp(self):
        self.owner = CustomUser.objects.create_user(
            email='owner@example.com',
            username='owner',
            password='test-password',
        )
        self.other_user = CustomUser.objects.create_user(
            email='other@example.com',
            username='other',
            password='test-password',
        )
        self.category = Category.objects.create(name='Technology')

    def test_api_routes_are_grouped_by_resource(self):
        blog = Blog.objects.create(user=self.owner, title='Routes post')
        self.assertEqual(reverse('register'), '/api/register/')
        self.assertEqual(reverse('blog_list_create'), '/api/blogs/')
        self.assertEqual(reverse('api_blog_detail', args=[blog.pk]), '/api/blogs/{}/'.format(blog.pk))
        self.assertEqual(reverse('blog_like', args=[blog.pk]), '/api/blogs/{}/like/'.format(blog.pk))
        self.assertEqual(reverse('blog_comment', args=[blog.pk]), '/api/blogs/{}/comments/'.format(blog.pk))
        self.assertEqual(reverse('category_list'), '/api/categories/')

    def test_blog_search_category_filter_and_pagination(self):
        for index in range(11):
            Blog.objects.create(
                user=self.owner,
                title='Django post {}'.format(index),
                category=self.category,
            )
        Blog.objects.create(user=self.owner, title='Cooking')

        response = self.client.get(
            reverse('blog_list_create'),
            {'search': 'django', 'category': self.category.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 11)
        self.assertEqual(len(response.data['results']), 10)
        self.assertIsNotNone(response.data['next'])
        self.assertEqual(response.data['results'][0]['category_name'], 'Technology')

    def test_only_blog_owner_can_update_or_delete(self):
        blog = Blog.objects.create(user=self.owner, title='Owned post')
        self.client.force_authenticate(self.other_user)

        response = self.client.patch(
            reverse('api_blog_detail', args=[blog.pk]),
            {'title': 'Changed'},
        )

        self.assertEqual(response.status_code, 403)
        blog.refresh_from_db()
        self.assertEqual(blog.title, 'Owned post')

    def test_profile_token_and_schema_routes_are_not_exposed(self):
        for path in (
            '/api/profile/',
            '/api/token/refresh/',
            '/api/schema/redoc/',
        ):
            with self.subTest(path=path):
                with self.assertRaises(Resolver404):
                    resolve(path)

    def test_swagger_and_schema_routes_are_available(self):
        for path in ('/api/schema/', '/api/schema/swagger-ui/'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)

        schema = self.client.get('/api/schema/')
        self.assertNotIn('/api/login/', schema.data['paths'])
        self.assertIn('/api/register/', schema.data['paths'])

    def test_registration_and_login_return_jwt_tokens(self):
        response = self.client.post(reverse('register'), {
            'username': 'new-user',
            'email': 'new@example.com',
            'password': 'Strong-test-password-2026',
        })
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('password', response.data['user'])
        self.assertTrue(
            CustomUser.objects.get(email='new@example.com').check_password(
                'Strong-test-password-2026'
            )
        )

        response = self.client.post(reverse('login'), {
            'email': 'new@example.com',
            'password': 'Strong-test-password-2026',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_html_blog_pages_render_with_categories(self):
        blog = Blog.objects.create(
            user=self.owner,
            title='Public post',
            category=self.category,
        )

        list_response = self.client.get(reverse('blog_list'))
        detail_response = self.client.get(
            reverse('blog_page_detail', args=[blog.pk])
        )

        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, 'Technology')
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, 'Public post')

    def test_comment_username_and_delete(self):
        blog = Blog.objects.create(user=self.owner, title='Commented post')
        comment = Comment.objects.create(
            user=self.owner,
            blog=blog,
            content='First comment',
        )
        self.client.force_authenticate(self.owner)

        response = self.client.get(reverse('blog_comment', args=[blog.pk]))
        self.assertEqual(response.data[0]['username'], 'owner')

        response = self.client.delete(
            reverse('blog_comment', args=[blog.pk]),
            {'comment_id': comment.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())
