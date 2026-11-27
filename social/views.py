
from django.db.models import Case, When, Value, IntegerField
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST

from .models import Post, Comment, Like, Follow, Profile


# HOME PAGE
@login_required(login_url='login')
def home(request):
    followed_ids = list(
        Follow.objects.filter(
            follower=request.user
        ).values_list('following_id', flat=True)
    )

    priority_ids = followed_ids + [request.user.id]

    posts = Post.objects.annotate(
        feed_priority=Case(
            When(user_id__in=priority_ids, then=Value(0)),
            default=Value(1),
            output_field=IntegerField()
        )
    ).order_by('feed_priority', '-created_at')

    liked_post_ids = list(
        Like.objects.filter(
            user=request.user
        ).values_list('post_id', flat=True)
    )

    return render(request, 'social/home.html', {
        'posts': posts,
        'followed_ids': followed_ids,
        'liked_post_ids': liked_post_ids,
    })


# REGISTER
def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            Profile.objects.get_or_create(user=user)
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'social/register.html', {'form': form})


# LOGIN
def user_login(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            login(request, form.get_user())
            return redirect('home')
    else:
        form = AuthenticationForm()

    return render(request, 'social/login.html', {'form': form})


# CREATE POST
@login_required(login_url='login')
def create_post(request):
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        image = request.FILES.get('image')

        if content or image:
            Post.objects.create(
                user=request.user,
                content=content,
                image=image
            )

    return redirect('home')


# DELETE POST
@login_required(login_url='login')
@require_POST
def delete_post(request, post_id):
    post = get_object_or_404(
        Post,
        id=post_id,
        user=request.user
    )

    if post.image:
        post.image.delete(save=False)

    post.delete()

    return redirect('home')


# LIKE / UNLIKE POST
@login_required(login_url='login')
@require_POST
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    like, created = Like.objects.get_or_create(
        post=post,
        user=request.user
    )

    if not created:
        like.delete()

    return redirect('home')


# ADD COMMENT
@login_required(login_url='login')
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == 'POST':
        content = request.POST.get('content', '').strip()

        if content:
            Comment.objects.create(
                post=post,
                user=request.user,
                content=content
            )

    return redirect('home')


# FOLLOW / UNFOLLOW
@login_required(login_url='login')
def follow_user(request, user_id):
    target = get_object_or_404(User, id=user_id)

    if request.method == 'POST' and target != request.user:
        follow, created = Follow.objects.get_or_create(
            follower=request.user,
            following=target
        )

        if not created:
            follow.delete()

    return redirect('home')


# LOGOUT
def user_logout(request):
    logout(request)
    return redirect('login')


# USER PROFILE
@login_required(login_url='login')
def profile(request, username):
    profile_user = get_object_or_404(User, username=username)

    user_posts = Post.objects.filter(
        user=profile_user
    ).order_by('-created_at')

    followers_count = Follow.objects.filter(
        following=profile_user
    ).count()

    following_count = Follow.objects.filter(
        follower=profile_user
    ).count()

    is_following = Follow.objects.filter(
        follower=request.user,
        following=profile_user
    ).exists()

    profile_data, created = Profile.objects.get_or_create(
        user=profile_user
    )

    return render(request, 'social/profile.html', {
        'profile_user': profile_user,
        'user_posts': user_posts,
        'profile_data': profile_data,
        'followers_count': followers_count,
        'following_count': following_count,
        'is_following': is_following,
    })
