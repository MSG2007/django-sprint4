from django.shortcuts import render


def csrf_error(request, reason=''):
    return render(request, 'pages/403csrf.html', status=403)


def not_found(request, exception):
    return render(request, 'pages/404.html', status=404)


def internal_error(request):
    return render(request, 'pages/500.html', status=500)
