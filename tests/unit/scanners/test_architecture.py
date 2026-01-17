import textwrap
from codecto.scanners.architecture.coupling import (
    analyse_class_metrics,
    analyse_module_metrics,
)


def test_god_module_detection():
    # A module with 31 public functions should trigger GOD_MODULE_DEF_THRESHOLD (30)
    source = textwrap.dedent(
        "\n".join([f"def func_{i}(): pass" for i in range(35)])
    )
    
    metrics = analyse_module_metrics(source, "test.py")
    
    assert metrics.public_def_count == 35
    assert metrics.is_god_module is True


def test_god_class_detection():
    # A class with 25 public methods should trigger GOD_CLASS_METHOD_THRESHOLD (20)
    source = "class MassiveClass:\n" + "\n".join([f"    def func_{i}(self): pass" for i in range(25)])
    
    metrics_list = analyse_class_metrics(source, "test.py")
    assert len(metrics_list) == 1
    
    cm = metrics_list[0]
    assert cm.name == "MassiveClass"
    assert cm.public_method_count == 25
    assert cm.is_god_class is True


def test_srp_violation_detection():
    # A class with methods like get_*, save_*, send_*, render_*, delete_* 
    # should trigger SRP_CONCERN_THRESHOLD (5)
    source = textwrap.dedent("""
        class MultiConcern:
            def get_user(self): pass
            def get_order(self): pass
            
            def save_user(self): pass
            def save_order(self): pass
            
            def send_email(self): pass
            def send_alert(self): pass
            
            def render_header(self): pass
            def render_footer(self): pass
            
            def delete_user(self): pass
            def delete_order(self): pass
    """)
    
    metrics_list = analyse_class_metrics(source, "test.py")
    assert len(metrics_list) == 1
    
    cm = metrics_list[0]
    assert cm.name == "MultiConcern"
    # It has 5 concern groups: get, save, send, render, delete
    assert len(cm.concern_groups) == 5
    assert cm.has_srp_violation is True
    assert cm.is_god_class is False  # Only 10 methods, below threshold
