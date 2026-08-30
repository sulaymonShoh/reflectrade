from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import User
from django.core import mail
from .models import Trade, AccountSettings
from .services import calculate_dashboard_stats, get_equity_curve_data


class TradeModelAndCalculationsTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testtrader', password='password123')
        self.settings = AccountSettings.get_settings(self.user)
        self.settings.initial_balance = Decimal('10000.00')
        self.settings.save()

    def test_long_winning_trade_calculations(self):
        trade = Trade.objects.create(
            user=self.user,
            ticker='NVDA',
            status='CLOSED',
            quantity=Decimal('100.0000'),
            entry_price=Decimal('100.0000'),
            stop_loss=Decimal('95.0000'),
            target_price=Decimal('115.0000'),
            exit_price=Decimal('110.0000'),
            commission=Decimal('5.00'),
            setup='Breakout',
            entry_trigger='5m Close above resistance',
            exit_trigger='Target 1 Hit'
        )
        self.assertEqual(trade.pnl, Decimal('995.00'))
        self.assertEqual(round(trade.pnl_percent, 2), Decimal('9.95'))
        self.assertEqual(trade.risk_amount, Decimal('500.00'))
        self.assertEqual(trade.risk_percent, Decimal('5.00'))
        self.assertEqual(trade.planned_rr, Decimal('3.00'))
        self.assertEqual(round(trade.realized_rr, 2), Decimal('1.99'))
        self.assertTrue(trade.is_winner)
        self.assertFalse(trade.is_loser)

    def test_long_losing_trade_calculations(self):
        trade = Trade.objects.create(
            user=self.user,
            ticker='TSLA',
            status='CLOSED',
            quantity=Decimal('50.0000'),
            entry_price=Decimal('200.0000'),
            stop_loss=Decimal('190.0000'),
            target_price=Decimal('230.0000'),
            exit_price=Decimal('189.5000'),
            commission=Decimal('2.50'),
        )
        self.assertEqual(trade.pnl, Decimal('-527.50'))
        self.assertEqual(trade.risk_amount, Decimal('500.00'))
        self.assertEqual(trade.risk_percent, Decimal('5.00'))
        self.assertTrue(trade.is_loser)
        self.assertFalse(trade.is_winner)

    def test_cancelled_trade_has_zero_pnl(self):
        trade = Trade.objects.create(
            user=self.user,
            ticker='AAPL',
            status='CANCELLED',
            quantity=Decimal('50.0000'),
            entry_price=Decimal('150.0000'),
            stop_loss=Decimal('145.0000'),
            target_price=Decimal('165.0000'),
        )
        self.assertEqual(trade.pnl, Decimal('0.00'))
        self.assertTrue(trade.is_cancelled)


class StatisticsServiceTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='statstrader', password='password123')
        self.settings = AccountSettings.get_settings(self.user)
        self.settings.initial_balance = Decimal('10000.00')
        self.settings.save()

        now = timezone.now()
        # Trade 1: Win +$500
        Trade.objects.create(
            user=self.user,
            ticker='WIN1', status='CLOSED', quantity=Decimal('10'),
            entry_price=Decimal('100'), stop_loss=Decimal('90'), target_price=Decimal('150'),
            exit_price=Decimal('150'), commission=Decimal('0'),
            entry_date=now
        )
        # Trade 2: Win +$300
        Trade.objects.create(
            user=self.user,
            ticker='WIN2', status='CLOSED', quantity=Decimal('10'),
            entry_price=Decimal('100'), stop_loss=Decimal('90'), target_price=Decimal('130'),
            exit_price=Decimal('130'), commission=Decimal('0'),
            entry_date=now
        )
        # Trade 3: Loss -$200
        Trade.objects.create(
            user=self.user,
            ticker='LOSS1', status='CLOSED', quantity=Decimal('10'),
            entry_price=Decimal('100'), stop_loss=Decimal('80'), target_price=Decimal('140'),
            exit_price=Decimal('80'), commission=Decimal('0'),
            entry_date=now
        )

    def test_dashboard_stats_computations(self):
        stats = calculate_dashboard_stats(user=self.user)
        self.assertEqual(stats['initial_balance'], Decimal('10000.00'))
        self.assertEqual(stats['current_balance'], Decimal('10600.00'))
        self.assertEqual(stats['total_pnl'], Decimal('600.00'))
        self.assertEqual(stats['win_rate'], 66.7)
        self.assertEqual(stats['profit_factor'], 4.0)

    def test_equity_curve_data(self):
        curve = get_equity_curve_data(user=self.user)
        self.assertEqual(len(curve['balances']), 4)  # Start + 3 closed trades
        self.assertEqual(curve['balances'][0], 10000.0)
        self.assertEqual(curve['balances'][-1], 10600.0)


class MultiUserAuthenticationAndIsolationTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user1 = User.objects.create_user(username='trader1', email='trader1@test.com', password='password123')
        self.user2 = User.objects.create_user(username='trader2', email='trader2@test.com', password='password123')

        # Trader 1 trade
        self.trade1 = Trade.objects.create(
            user=self.user1,
            ticker='TRADER1_CO',
            status='CLOSED',
            quantity=Decimal('50'),
            entry_price=Decimal('100'),
            stop_loss=Decimal('90'),
            target_price=Decimal('120'),
            exit_price=Decimal('115'),
            setup='User1 Setup'
        )

        # Trader 2 trade
        self.trade2 = Trade.objects.create(
            user=self.user2,
            ticker='TRADER2_CO',
            status='CLOSED',
            quantity=Decimal('50'),
            entry_price=Decimal('100'),
            stop_loss=Decimal('90'),
            target_price=Decimal('120'),
            exit_price=Decimal('110'),
            setup='User2 Setup'
        )

    def test_unauthenticated_requests_redirected_to_login(self):
        res = self.client.get(reverse('journal:index'))
        self.assertEqual(res.status_code, 302)
        self.assertIn('/login/', res.url)

    def test_trader1_cannot_see_trader2_trades(self):
        self.client.login(username='trader1', password='password123')
        res = self.client.get(reverse('journal:index'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'TRADER1_CO')
        self.assertNotContains(res, 'TRADER2_CO')

    def test_trader1_cannot_edit_or_delete_trader2_trade(self):
        self.client.login(username='trader1', password='password123')

        # Attempt to GET edit modal for trader 2's trade
        res_edit = self.client.get(reverse('journal:trade_edit', args=[self.trade2.pk]))
        self.assertEqual(res_edit.status_code, 404)

        # Attempt to DELETE trader 2's trade
        res_del = self.client.delete(reverse('journal:trade_delete', args=[self.trade2.pk]))
        self.assertEqual(res_del.status_code, 404)
        self.assertTrue(Trade.objects.filter(pk=self.trade2.pk).exists())

    def test_trade_created_is_scoped_to_logged_in_user(self):
        self.client.login(username='trader1', password='password123')
        post_data = {
            'ticker': 'GOOG',
            'status': 'CLOSED',
            'quantity': '10',
            'entry_price': '100',
            'stop_loss': '90',
            'target_price': '120',
            'exit_price': '115',
            'commission': '0',
        }
        res = self.client.post(reverse('journal:trade_create'), post_data)
        self.assertEqual(res.status_code, 200)
        new_trade = Trade.objects.get(ticker='GOOG')
        self.assertEqual(new_trade.user, self.user1)

    def test_in_app_password_change(self):
        self.client.login(username='trader1', password='password123')
        change_data = {
            'action': 'save_password',
            'old_password': 'password123',
            'new_password1': 'newsecurepassword456',
            'new_password2': 'newsecurepassword456',
        }
        res = self.client.post(reverse('journal:account_settings'), change_data)
        self.assertEqual(res.status_code, 200)

        # Verify new password works
        self.user1.refresh_from_db()
        self.assertTrue(self.user1.check_password('newsecurepassword456'))

    def test_backup_email_update(self):
        self.client.login(username='trader1', password='password123')
        profile_data = {
            'action': 'save_profile',
            'email': 'newbackup@domain.com',
        }
        res = self.client.post(reverse('journal:account_settings'), profile_data)
        self.assertEqual(res.status_code, 200)
        self.user1.refresh_from_db()
        self.assertEqual(self.user1.email, 'newbackup@domain.com')

    def test_forgot_password_reset_email_trigger(self):
        res = self.client.post(reverse('password_reset'), {
            'email': 'trader1@test.com'
        })
        self.assertEqual(res.status_code, 302)
        # Check an email was sent to console backend
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Password Reset', mail.outbox[0].subject)
        self.assertIn('password-reset-confirm', mail.outbox[0].body)
