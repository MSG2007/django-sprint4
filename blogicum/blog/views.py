from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import InvalidPage, Paginator
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST
from django.views.generic import CreateView

from .forms import AccountForm, PublicationForm, ResponseForm
from .models import Category, Post

POSTS_PER_PAGE = 10


def prepare_posts(posts, *, published_only=True):
    """Подготовить публикации и добавить число комментариев."""
    if published_only:
        posts = posts.filter(
            is_published=True,
            category__is_published=True,
            pub_date__lte=timezone.now(),
        )
    return (
        posts.select_related('author', 'category', 'location')
        .annotate(comment_count=Count('comments'))
        .order_by(*Post._meta.ordering)
    )


def paginate_posts(request, posts):
    paginator = Paginator(posts, POSTS_PER_PAGE)
    page_number = request.GET.get('page') or 1
    if page_number == 'last':
        page_number = paginator.num_pages
    try:
        return paginator.page(page_number)
    except InvalidPage as error:
        raise Http404(str(error)) from error


def index(request):
    posts = prepare_posts(Post.objects.all())
    return render(request, 'blog/index.html', {
        'page_obj': paginate_posts(request, posts),
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    posts = prepare_posts(category.post_set.all())
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': paginate_posts(request, posts),
    })


def profile(request, username):
    account = get_object_or_404(get_user_model(), username=username)
    posts = prepare_posts(
        account.post_set.all(),
        published_only=request.user != account,
    )
    return render(request, 'blog/profile.html', {
        'profile': account,
        'page_obj': paginate_posts(request, posts),
    })


class RegistrationPage(CreateView):
    template_name = 'registration/registration_form.html'
    form_class = UserCreationForm
    success_url = reverse_lazy('login')


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def edit_profile(request):
    form = AccountForm(request.POST or None, instance=request.user)
    if form.is_valid():
        account = form.save()
        return redirect('blog:profile', username=account.username)
    return render(request, 'blog/user.html', {'form': form})


def render_post(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.select_related('author'),
    })


def post_detail(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        post = get_object_or_404(
            prepare_posts(Post.objects.all()), pk=post_id,
        )
    return render_post(request, post, ResponseForm())


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def create_post(request):
    form = PublicationForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        form.instance.author = request.user
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    form = PublicationForm(
        request.POST or None, request.FILES or None, instance=post,
    )
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {
        'form': PublicationForm(instance=post),
    })


def get_comment_post(request, post_id):
    posts = Post.objects.all()
    visible_posts = prepare_posts(posts) | posts.filter(author=request.user)
    return get_object_or_404(visible_posts, pk=post_id)


@login_required
@require_POST
def add_comment(request, post_id):
    post = get_comment_post(request, post_id)
    form = ResponseForm(request.POST)
    if form.is_valid():
        form.instance.author = request.user
        form.instance.post = post
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render_post(request, post, form)


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def edit_comment(request, post_id, comment_id):
    post = get_comment_post(request, post_id)
    comment = get_object_or_404(post.comments, pk=comment_id)
    if comment.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    form = ResponseForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment, 'form': form,
    })


@login_required
@require_http_methods(['GET', 'HEAD', 'POST'])
def delete_comment(request, post_id, comment_id):
    post = get_comment_post(request, post_id)
    comment = get_object_or_404(post.comments, pk=comment_id)
    if comment.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
