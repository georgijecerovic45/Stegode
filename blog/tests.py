"""
Automated tests for blog Markdown rendering and @mention notifications.

Run with:
    python manage.py test blog
"""

from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser, Notification
from blog.models import BlogPost
from blog.templatetags.stegode_text import render_stegode_text


class BlogFormattingAndMentionTests(TestCase):
    def setUp(self):
        self.author = CustomUser.objects.create_user(
            username='writer',
            email='writer@example.com',
            full_name='Writer User',
            phone='6666666666',
            password='StrongPassword123!',
            is_active=True,
        )
        self.mentioned = CustomUser.objects.create_user(
            username='teammate',
            email='teammate@example.com',
            full_name='Team Mate',
            phone='7777777777',
            password='StrongPassword123!',
            is_active=True,
        )
        self.post = BlogPost.objects.create(
            author=self.author,
            title='Code Notes',
            content='Hello world',
            privacy='public',
        )

    def test_markdown_filter_escapes_html_and_renders_code_and_mentions(self):
        """Raw script tags are escaped while code blocks and @mentions render safely."""
        raw = 'Hi @teammate <script>alert(1)</script>\n```python\nprint("hi")\n```'
        html = str(render_stegode_text(raw))

        self.assertNotIn('<script>', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('href="/teammate/"', html)
        self.assertIn('<pre ', html)
        self.assertIn('python', html)

    def test_code_blocks_get_a_copy_button(self):
        """Each fenced code block has one Copy button, and the code is not stored twice."""
        html = str(render_stegode_text('Before\n```bash\necho "hi" <ok>\n```\nAfter'))

        self.assertEqual(html.count('class="code-copy'), 1)
        self.assertIn('aria-label="Copy code"', html)
        self.assertIn('<span>bash</span>', html)
        self.assertIn('class="code-block', html)
        self.assertIn('<code>echo &quot;hi&quot; &lt;ok&gt;</code>', html)
        self.assertNotIn('data-copy', html)

    def test_inline_code_gets_no_copy_button(self):
        """Only fenced blocks get a button; `inline` code stays plain."""
        html = str(render_stegode_text('Run `npm test` first'))

        self.assertNotIn('code-copy', html)

    def test_post_page_loads_the_copy_script(self):
        """The post page includes the small script that makes the buttons work."""
        response = self.client.get(reverse('blog:post_detail', kwargs={'slug': self.post.slug}))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'js/code-copy.js')

    def test_comment_mention_creates_notification(self):
        """Mentioning @teammate in a comment sends them a notification."""
        self.client.force_login(self.author)
        url = reverse('blog:post_detail', kwargs={'slug': self.post.slug})
        self.client.post(url, {'content': 'Great catch @teammate!'})

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.mentioned,
                actor=self.author,
                verb__icontains='mentioned you',
            ).exists()
        )
