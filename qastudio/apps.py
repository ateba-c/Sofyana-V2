from django.apps import AppConfig


class QaStudioConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'qastudio'
    verbose_name = 'QA Studio'

    def ready(self):
        from django.db.models.signals import post_delete, post_save
        from quiz import taxonomy
        from .models import SkillCertification
        post_save.connect(taxonomy.invalidate, sender=SkillCertification, weak=False,
                          dispatch_uid='qa_cert_save_inv')
        post_delete.connect(taxonomy.invalidate, sender=SkillCertification, weak=False,
                            dispatch_uid='qa_cert_del_inv')
