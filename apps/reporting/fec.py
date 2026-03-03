import csv
from io import StringIO
from django.utils import timezone
from apps.ledger.models import JournalEntryLine
from apps.tenants.models import Tenant

class FECExportService:
    @staticmethod
    def generate_fec_csv(tenant_id, fiscal_year_id):
        # The 18 DGFiP required fields
        fec_headers = [
            "JournalCode",       # 1
            "JournalLib",        # 2
            "EcritureNum",       # 3
            "EcritureDate",      # 4 (YYYYMMDD)
            "CompteNum",         # 5
            "CompteLib",         # 6
            "CompAuxNum",        # 7 (Optional for this prototype)
            "CompAuxLib",        # 8 (Optional for this prototype)
            "PieceRef",          # 9
            "PieceDate",         # 10
            "EcritureLib",       # 11
            "Debit",             # 12
            "Credit",            # 13
            "EcritureLet",       # 14
            "DateLet",           # 15
            "ValidDate",         # 16
            "Montantdevise",     # 17 (Optional)
            "Idevise"            # 18 (Optional)
        ]

        lines = JournalEntryLine.objects.filter(
            tenant_id=tenant_id,
            entry__fiscal_year_id=fiscal_year_id,
            entry__status='POSTED'
        ).select_related('entry__journal', 'account').order_by('entry__date', 'entry__entry_number')

        f = StringIO()
        writer = csv.writer(f, delimiter='|', lineterminator='\r\n')
        writer.writerow(fec_headers)

        for line in lines:
            row = [
                line.entry.journal.code,
                line.entry.journal.name,
                line.entry.entry_number,
                line.entry.date.strftime('%Y%m%d'),
                line.account.number,
                line.account.label,
                "",  # CompAuxNum (Auxiliary account number)
                "",  # CompAuxLib (Auxiliary account label)
                line.entry.reference or "-",
                line.entry.date.strftime('%Y%m%d'), # PieceDate typically same as EcritureDate for simplified entries
                line.label,
                f"{line.debit:.2f}".replace('.', ','),
                f"{line.credit:.2f}".replace('.', ','),
                line.reconciliation_code or "",
                "", # DateLet (Reconciliation date - not currently tracked in model, could be added later)
                line.entry.updated_at.strftime('%Y%m%d'), # ValidDate
                "", # Montantdevise
                ""  # Idevise
            ]
            writer.writerow(row)

        return f.getvalue()
