from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Sum, Count
from .models import UserProfile, MenuItem, Category, Order, Table, OrderItem
from .forms import LoginForm, UserForm, UserProfileForm, MenuItemForm, CategoryForm, OrderForm, TableForm


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password')
    else:
        form = LoginForm()

    return render(request, 'login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user, role='staff')

    context = {
        'role': profile.role,
        'total_orders': Order.objects.count(),
        'pending_orders': Order.objects.filter(status='pending').count(),
        'total_menu_items': MenuItem.objects.count(),
        'total_staff': UserProfile.objects.count(),
        'recent_orders': Order.objects.all().order_by('-created_at')[:5],
    }
    return render(request, 'dashboard.html', context)


# Menu Item CRUD
@login_required
def menu_list(request):
    menu_items = MenuItem.objects.all().select_related('category')
    return render(request, 'menu/list.html', {'menu_items': menu_items})


@login_required
def menu_create(request):
    if request.method == 'POST':
        form = MenuItemForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Menu item created successfully!')
            return redirect('menu_list')
    else:
        form = MenuItemForm()
    return render(request, 'menu/create.html', {'form': form})


@login_required
def menu_update(request, pk):
    menu_item = get_object_or_404(MenuItem, pk=pk)
    if request.method == 'POST':
        form = MenuItemForm(request.POST, instance=menu_item)
        if form.is_valid():
            form.save()
            messages.success(request, 'Menu item updated successfully!')
            return redirect('menu_list')
    else:
        form = MenuItemForm(instance=menu_item)
    return render(request, 'menu/update.html', {'form': form, 'menu_item': menu_item})


@login_required
def menu_delete(request, pk):
    menu_item = get_object_or_404(MenuItem, pk=pk)
    if request.method == 'POST':
        menu_item.delete()
        messages.success(request, 'Menu item deleted successfully!')
        return redirect('menu_list')
    return render(request, 'menu/delete.html', {'menu_item': menu_item})


# Category CRUD
@login_required
def category_list(request):
    categories = Category.objects.all()
    return render(request, 'category/list.html', {'categories': categories})


@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created successfully!')
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(request, 'category/create.html', {'form': form})


@login_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully!')
            return redirect('category_list')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'category/update.html', {'form': form, 'category': category})


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted successfully!')
        return redirect('category_list')
    return render(request, 'category/delete.html', {'category': category})


# Order CRUD
@login_required
def order_list(request):
    orders = Order.objects.all().order_by('-created_at')
    return render(request, 'orders/list.html', {'orders': orders})


@login_required
def order_create(request):
    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.staff = request.user
            order.save()

            # Get selected menu items from POST data
            menu_items = request.POST.getlist('menu_items')
            quantities = request.POST.getlist('quantities')

            total = 0
            for i, item_id in enumerate(menu_items):
                if item_id:
                    menu_item = MenuItem.objects.get(id=item_id)
                    quantity = int(quantities[i]) if i < len(quantities) and quantities[i] else 1
                    OrderItem.objects.create(
                        order=order,
                        menu_item=menu_item,
                        quantity=quantity,
                        price=menu_item.price
                    )
                    total += menu_item.price * quantity

            order.total_amount = total
            order.save()

            messages.success(request, 'Order created successfully!')
            return redirect('order_list')
    else:
        form = OrderForm()

    menu_items = MenuItem.objects.filter(is_available=True)
    return render(request, 'orders/create.html', {'form': form, 'menu_items': menu_items})


@login_required
def order_update(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        form = OrderForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, 'Order updated successfully!')
            return redirect('order_list')
    else:
        form = OrderForm(instance=order)
    return render(request, 'orders/update.html', {'form': form, 'order': order})


@login_required
def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        order.delete()
        messages.success(request, 'Order deleted successfully!')
        return redirect('order_list')
    return render(request, 'orders/delete.html', {'order': order})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    order_items = order.items.all()
    return render(request, 'orders/detail.html', {'order': order, 'order_items': order_items})


# Staff CRUD
@login_required
def staff_list(request):
    try:
        profile = request.user.userprofile
        if profile.role not in ['admin', 'manager']:
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('dashboard')
    except UserProfile.DoesNotExist:
        messages.error(request, 'Profile not found.')
        return redirect('dashboard')

    staff_members = UserProfile.objects.all().select_related('user')
    return render(request, 'staff/list.html', {'staff_members': staff_members})


@login_required
def staff_create(request):
    try:
        profile = request.user.userprofile
        if profile.role not in ['admin', 'manager']:
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('dashboard')
    except UserProfile.DoesNotExist:
        messages.error(request, 'Profile not found.')
        return redirect('dashboard')

    if request.method == 'POST':
        user_form = UserForm(request.POST)
        profile_form = UserProfileForm(request.POST)

        if user_form.is_valid() and profile_form.is_valid():
            user = user_form.save(commit=False)
            user.set_password(user_form.cleaned_data['password'])
            user.save()

            profile = profile_form.save(commit=False)
            profile.user = user
            profile.save()

            messages.success(request, 'Staff member created successfully!')
            return redirect('staff_list')
    else:
        user_form = UserForm()
        profile_form = UserProfileForm()

    return render(request, 'staff/create.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })


@login_required
def staff_update(request, pk):
    try:
        profile = request.user.userprofile
        if profile.role not in ['admin', 'manager']:
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('dashboard')
    except UserProfile.DoesNotExist:
        messages.error(request, 'Profile not found.')
        return redirect('dashboard')

    user_profile = get_object_or_404(UserProfile, pk=pk)
    user = user_profile.user

    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=user)
        profile_form = UserProfileForm(request.POST, instance=user_profile)

        if user_form.is_valid() and profile_form.is_valid():
            if user_form.cleaned_data['password']:
                user.set_password(user_form.cleaned_data['password'])
            user_form.save()
            profile_form.save()

            messages.success(request, 'Staff member updated successfully!')
            return redirect('staff_list')
    else:
        user_form = UserForm(instance=user)
        user_form.fields['password'].required = False
        profile_form = UserProfileForm(instance=user_profile)

    return render(request, 'staff/update.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'staff_member': user_profile
    })


@login_required
def staff_delete(request, pk):
    try:
        profile = request.user.userprofile
        if profile.role not in ['admin', 'manager']:
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('dashboard')
    except UserProfile.DoesNotExist:
        messages.error(request, 'Profile not found.')
        return redirect('dashboard')

    user_profile = get_object_or_404(UserProfile, pk=pk)
    if request.method == 'POST':
        user = user_profile.user
        user.delete()
        messages.success(request, 'Staff member deleted successfully!')
        return redirect('staff_list')

    return render(request, 'staff/delete.html', {'staff_member': user_profile})


# Table CRUD
@login_required
def table_list(request):
    tables = Table.objects.all().order_by('table_number')
    return render(request, 'table/list.html', {'tables': tables})


@login_required
def table_create(request):
    if request.method == 'POST':
        form = TableForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Table created successfully!')
            return redirect('table_list')
    else:
        form = TableForm()
    return render(request, 'table/create.html', {'form': form})


@login_required
def table_update(request, pk):
    table = get_object_or_404(Table, pk=pk)
    if request.method == 'POST':
        form = TableForm(request.POST, instance=table)
        if form.is_valid():
            form.save()
            messages.success(request, 'Table updated successfully!')
            return redirect('table_list')
    else:
        form = TableForm(instance=table)
    return render(request, 'table/update.html', {'form': form, 'table': table})


@login_required
def table_delete(request, pk):
    table = get_object_or_404(Table, pk=pk)
    if request.method == 'POST':
        table.delete()
        messages.success(request, 'Table deleted successfully!')
        return redirect('table_list')
    return render(request, 'table/delete.html', {'table': table})