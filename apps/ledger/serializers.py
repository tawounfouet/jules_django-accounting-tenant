from rest_framework import serializers
from apps.ledger.models import JournalEntry, JournalEntryLine

class JournalEntryLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = JournalEntryLine
        fields = ['account', 'label', 'debit', 'credit']

class JournalEntrySerializer(serializers.ModelSerializer):
    lines = JournalEntryLineSerializer(many=True, read_only=True)

    class Meta:
        model = JournalEntry
        fields = ['id', 'journal', 'entry_number', 'date', 'reference', 'status', 'total_debit', 'total_credit', 'lines']
