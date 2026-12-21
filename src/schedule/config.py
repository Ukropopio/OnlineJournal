"""
Add Schedule

<li>
    <a class="side-nav__link {% if current_path == '/schedule' %}is-active{% endif %}"
    href="{{ url_for('schedule_page') }}"
    {% if current_path == '/schedule' %}aria-current="page"{% endif %}>{{ icon('schedule') }} <span>Schedule</span></a>
</li>

"""
