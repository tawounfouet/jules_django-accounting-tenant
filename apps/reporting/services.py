from django.db.models import Sum
from apps.ledger.models import JournalEntryLine

class TrialBalanceService:
    @staticmethod
    def get_trial_balance(tenant_id, fiscal_year_id):
        lines = JournalEntryLine.objects.filter(
            tenant_id=tenant_id,
            entry__fiscal_year_id=fiscal_year_id,
            entry__status='POSTED'
        ).values('account__number', 'account__label').annotate(
            total_debit=Sum('debit'),
            total_credit=Sum('credit')
        ).order_fields('account__number')

        result = []
        for line in lines:
            balance = line['total_debit'] - line['total_credit']
            result.append({
                'account': line['account__number'],
                'label': line['account__label'],
                'debit': line['total_debit'],
                'credit': line['total_credit'],
                'debit_balance': balance if balance > 0 else 0,
                'credit_balance': -balance if balance < 0 else 0,
            })
        return result

class GeneralLedgerService:
    @staticmethod
    def get_general_ledger(tenant_id, fiscal_year_id, account_number=None):
        queryset = JournalEntryLine.objects.filter(
            tenant_id=tenant_id,
            entry__fiscal_year_id=fiscal_year_id,
            entry__status='POSTED'
        ).select_related('entry', 'account').order_by('account__number', 'entry__date')

        if account_number:
            queryset = queryset.filter(account__number=account_number)

        result = {}
        for line in queryset:
            acc_num = line.account.number
            if acc_num not in result:
                result[acc_num] = {
                    'account_label': line.account.label,
                    'lines': [],
                    'total_debit': 0,
                    'total_credit': 0
                }

            result[acc_num]['lines'].append({
                'date': line.entry.date,
                'journal': line.entry.journal.code,
                'reference': line.entry.reference,
                'label': line.label,
                'debit': line.debit,
                'credit': line.credit,
            })
            result[acc_num]['total_debit'] += line.debit
            result[acc_num]['total_credit'] += line.credit

        return result
