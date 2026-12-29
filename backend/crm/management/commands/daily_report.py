import csv, os
from pathlib import Path
from django.core.management.base import BaseCommand
from django.utils import timezone
from crm.models import Customer, Lead
from crm.views import summary
class Command(BaseCommand):
    help='Write a private organization-wide daily aggregate report.'
    def add_arguments(self,parser): parser.add_argument('--directory',default='/reports')
    def handle(self,*args,**options):
        path=Path(options['directory']); path.mkdir(parents=True,exist_ok=True)
        target=path/f'sales-{timezone.localdate().isoformat()}.csv'
        data=summary(Lead.objects.all(),Customer.objects.count())
        temp=target.with_suffix('.tmp')
        with temp.open('w',newline='',encoding='utf-8') as f:
            writer=csv.writer(f); writer.writerow(['Stage','Count','Value INR'])
            for row in data['stages']: writer.writerow([row['label'],row['count'],row['value']])
            writer.writerow(['Won revenue','',data['won_revenue']]); writer.writerow(['Win rate %','',data['win_rate']])
        os.replace(temp,target); self.stdout.write(str(target))
