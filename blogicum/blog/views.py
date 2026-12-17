from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, UpdateView,
)

from .forms import AccountForm, PublicationForm, ResponseForm
from .models import Category, Comment, Post


class PostFeed(ListView):
    """Общие настройки для трёх списков публикаций."""

    model = Post
    paginate_by = 10

    def get_queryset(self):
        return Post.objects.public().with_details()


class HomePage(PostFeed):
    template_name = 'blog/index.html'


class CategoryPage(PostFeed):
    template_name = 'blog/category.html'

    def get_queryset(self):
        self.category = get_object_or_404(
            Category, slug=self.kwargs['category_slug'], is_published=True,
        )
        return super().get_queryset().filter(category=self.category)

    def get_context_data(self, **kwargs):
        return super().get_context_data(category=self.category, **kwargs)


class ProfilePage(PostFeed):
    template_name = 'blog/profile.html'

    def get_queryset(self):
        self.profile = get_object_or_404(
            get_user_model(), username=self.kwargs['username'],
        )
        posts = Post.objects.visible_to(self.request.user).with_details()
        return posts.filter(author=self.profile)

    def get_context_data(self, **kwargs):
        return super().get_context_data(profile=self.profile, **kwargs)


class RegistrationPage(CreateView):
    template_name = 'registration/registration_form.html'
    form_class = UserCreationForm
    success_url = reverse_lazy('login')


class ProfileSettings(LoginRequiredMixin, UpdateView):
    template_name = 'blog/user.html'
    form_class = AccountForm

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse('blog:profile', args=[self.object.username])


class PostPage(DetailView):
    template_name = 'blog/detail.html'
    model = Post
    pk_url_kwarg = 'post_id'

    def get_queryset(self):
        return Post.objects.visible_to(self.request.user).with_details()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = ResponseForm()
        context['comments'] = self.object.comments.select_related('author')
        return context


class AuthorOnlyMixin(LoginRequiredMixin):
    """Проверка владельца объекта до любого изменения или удаления."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            target = self.get_object()
            if target.author_id != request.user.pk:
                return redirect('blog:post_detail', post_id=kwargs['post_id'])
        return super().dispatch(request, *args, **kwargs)


class NewPost(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PublicationForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('blog:profile', args=[self.request.user.username])


class PostEditor(AuthorOnlyMixin, UpdateView):
    model = Post
    form_class = PublicationForm
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.object.pk])


class PostRemoval(AuthorOnlyMixin, DeleteView):
    http_method_names = ['get', 'post', 'head', 'options']
    model = Post
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = PublicationForm(instance=self.object)
        return context

    def get_success_url(self):
        return reverse('blog:profile', args=[self.request.user.username])


class NewComment(LoginRequiredMixin, CreateView):
    model = Comment
    form_class = ResponseForm
    http_method_names = ['post', 'options']

    def post(self, request, *args, **kwargs):
        self.post_record = get_object_or_404(
            Post.objects.visible_to(request.user), pk=kwargs['post_id'],
        )
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.post = self.post_record
        return super().form_valid(form)

    def form_invalid(self, form):
        return render(self.request, 'blog/detail.html', {
            'post': self.post_record,
            'form': form,
            'comments': self.post_record.comments.select_related('author'),
        })

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.post_record.pk])


class CommentAccess(AuthorOnlyMixin):
    model = Comment
    template_name = 'blog/comment.html'
    pk_url_kwarg = 'comment_id'

    def get_queryset(self):
        post = get_object_or_404(
            Post.objects.visible_to(self.request.user),
            pk=self.kwargs['post_id'],
        )
        return Comment.objects.filter(post=post)

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.kwargs['post_id']])


class CommentEditor(CommentAccess, UpdateView):
    form_class = ResponseForm


class CommentRemoval(CommentAccess, DeleteView):
    http_method_names = ['get', 'post', 'head', 'options']
