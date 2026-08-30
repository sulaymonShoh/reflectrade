import os
from decimal import Decimal
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings
from django.contrib.auth.models import User
from PIL import Image, ImageDraw
from journal.models import Trade, AccountSettings


def create_sample_chart_image(ticker, title, filename, is_win=True):
    """Generates a stylish minimalist dark-mode candlestick chart simulation image."""
    media_dir = os.path.join(settings.MEDIA_ROOT, 'trade_screenshots')
    os.makedirs(media_dir, exist_ok=True)
    filepath = os.path.join(media_dir, filename)

    width, height = 900, 500
    img = Image.new('RGB', (width, height), color=(18, 18, 23))
    draw = ImageDraw.Draw(img)

    # Draw grid lines
    grid_color = (35, 38, 48)
    for y in range(50, height - 50, 50):
        draw.line([(60, y), (width - 40, y)], fill=grid_color, width=1)
    for x in range(80, width - 40, 80):
        draw.line([(x, 40), (x, height - 60)], fill=grid_color, width=1)

    # Title & Ticker Badge
    draw.rectangle([(20, 15), (140, 42)], fill=(30, 41, 59), outline=(71, 85, 105))
    draw.text((30, 20), f"{ticker} • 5m", fill=(226, 232, 240))
    draw.text((160, 20), title, fill=(148, 163, 184))

    # Draw simulated candles
    import random
    random.seed(hash(filename) % 10000)

    candle_x = 90
    cur_price = 200.0
    for i in range(18):
        delta = random.uniform(-12, 18) if is_win else random.uniform(-18, 10)
        open_p = cur_price
        close_p = open_p + delta
        high_p = max(open_p, close_p) + random.uniform(2, 8)
        low_p = min(open_p, close_p) - random.uniform(2, 8)
        cur_price = close_p

        # Map to pixel Y (invert since 0 is top)
        y_center = height / 2
        o_y = int(y_center - (open_p - 200) * 4)
        c_y = int(y_center - (close_p - 200) * 4)
        h_y = int(y_center - (high_p - 200) * 4)
        l_y = int(y_center - (low_p - 200) * 4)

        color = (34, 197, 94) if close_p >= open_p else (239, 68, 68)

        # Wick
        draw.line([(candle_x + 12, min(h_y, l_y)), (candle_x + 12, max(h_y, l_y))], fill=color, width=2)
        # Body
        top_y = min(o_y, c_y)
        bot_y = max(o_y, c_y)
        if bot_y == top_y:
            bot_y += 2
        draw.rectangle([(candle_x, top_y), (candle_x + 24, bot_y)], fill=color)

        candle_x += 40

    # Draw Entry, Stop, Target lines
    draw.line([(60, int(height * 0.52)), (width - 40, int(height * 0.52))], fill=(56, 189, 248), width=2)
    draw.text((width - 150, int(height * 0.52) - 15), "ENTRY LEVEL", fill=(56, 189, 248))

    draw.line([(60, int(height * 0.25)), (width - 40, int(height * 0.25))], fill=(34, 197, 94), width=2)
    draw.text((width - 150, int(height * 0.25) - 15), "TARGET (TP)", fill=(34, 197, 94))

    draw.line([(60, int(height * 0.72)), (width - 40, int(height * 0.72))], fill=(239, 68, 68), width=2)
    draw.text((width - 150, int(height * 0.72) - 15), "STOP LOSS", fill=(239, 68, 68))

    img.save(filepath, 'PNG')
    return f"trade_screenshots/{filename}"


class Command(BaseCommand):
    help = 'Seeds realistic trading journal sample data for a specified user or default superuser'

    def add_arguments(self, parser):
        parser.add_argument('--username', type=str, default='admin', help='Username to associate demo trades with')

    def handle(self, *args, **options):
        username = options['username']
        self.stdout.write(f"Ensuring user '{username}' exists...")

        user, created = User.objects.get_or_create(username=username, defaults={
            'email': 'reflectrade@gmail.com',
            'is_staff': True,
            'is_superuser': True,
        })
        if created:
            user.set_password('admin123')
            user.save()
            self.stdout.write(self.style.SUCCESS(f"Created default superuser '{username}' with password 'admin123'"))

        self.stdout.write(f"Initializing Account Settings for '{username}'...")
        settings = AccountSettings.get_settings(user)
        settings.initial_balance = Decimal('10000.00')
        settings.currency_symbol = '$'
        settings.save()

        self.stdout.write(f"Clearing previous demo trades for '{username}'...")
        Trade.objects.filter(user=user).delete()

        now = timezone.now()

        # Generate sample screenshots
        img1 = create_sample_chart_image('NVDA', 'Bull Flag Breakout on Heavy Volume', 'nvda_breakout.png', is_win=True)
        img2 = create_sample_chart_image('AAPL', '20 EMA Pullback Bounce', 'aapl_pullback.png', is_win=True)
        img3 = create_sample_chart_image('TSLA', 'Break of Structure Failed', 'tsla_reversal.png', is_win=False)
        img4 = create_sample_chart_image('BTCUSDT', 'Range High Liquidity Sweep', 'btc_sweep.png', is_win=True)
        img5 = create_sample_chart_image('MSFT', 'Morning Drive Cup & Handle', 'msft_breakout.png', is_win=True)
        img6 = create_sample_chart_image('AMD', 'Opening Range Breakout', 'amd_orb.png', is_win=False)

        sample_trades_data = [
            {
                'ticker': 'NVDA',
                'status': 'CLOSED',
                'entry_date': now - timedelta(days=14, hours=3),
                'exit_date': now - timedelta(days=14, hours=1),
                'quantity': Decimal('50.0000'),
                'entry_price': Decimal('122.5000'),
                'target_price': Decimal('131.0000'),
                'stop_loss': Decimal('119.5000'),
                'exit_price': Decimal('130.5000'),
                'commission': Decimal('1.50'),
                'setup': 'Bull Flag Breakout',
                'entry_trigger': '5m Candle Close above resistance + Volume Spike',
                'exit_trigger': 'Near Target Level (Take Profit Hit)',
                'emotion': 'Disciplined',
                'execution_rating': 5,
                'screenshot': img1,
                'notes': 'Clean consolidation after semiconductor earnings. Held patiently through minor pullback and exited right before round number resistance at $131.',
            },
            {
                'ticker': 'AAPL',
                'status': 'CLOSED',
                'entry_date': now - timedelta(days=12, hours=5),
                'exit_date': now - timedelta(days=12, hours=2),
                'quantity': Decimal('60.0000'),
                'entry_price': Decimal('224.0000'),
                'target_price': Decimal('232.0000'),
                'stop_loss': Decimal('221.0000'),
                'exit_price': Decimal('230.2000'),
                'commission': Decimal('2.00'),
                'setup': '20 EMA Pullback',
                'entry_trigger': 'Rejection Wick at 20 EMA + RSI Oversold Bounce',
                'exit_trigger': 'Trailing Stop triggered at new high',
                'emotion': 'Calm',
                'execution_rating': 5,
                'screenshot': img2,
                'notes': 'Waited for market open volatility to settle. Entered on clean wick rejection off dynamic support. Scaled out smoothly.',
            },
            {
                'ticker': 'TSLA',
                'status': 'CLOSED',
                'entry_date': now - timedelta(days=10, hours=4),
                'exit_date': now - timedelta(days=10, hours=3),
                'quantity': Decimal('40.0000'),
                'entry_price': Decimal('248.0000'),
                'target_price': Decimal('260.0000'),
                'stop_loss': Decimal('243.0000'),
                'exit_price': Decimal('242.8000'),
                'commission': Decimal('1.50'),
                'setup': 'Breakout Pullback',
                'entry_trigger': 'VWAP Cross Upward',
                'exit_trigger': 'Stop Loss Hit cleanly',
                'emotion': 'Anxious',
                'execution_rating': 4,
                'screenshot': img3,
                'notes': 'Broad market faced unexpected Fed speech headline selling off tech. Kept stop loss strictly in place and accepted the controlled loss.',
            },
            {
                'ticker': 'BTCUSDT',
                'status': 'CLOSED',
                'entry_date': now - timedelta(days=8, hours=12),
                'exit_date': now - timedelta(days=7, hours=18),
                'quantity': Decimal('0.3500'),
                'entry_price': Decimal('62400.0000'),
                'target_price': Decimal('65800.0000'),
                'stop_loss': Decimal('61200.0000'),
                'exit_price': Decimal('65200.0000'),
                'commission': Decimal('4.20'),
                'setup': 'Liquidity Sweep',
                'entry_trigger': '4h Liquidity grab below Asian Lows with bullish engulfing',
                'exit_trigger': 'Target Hit at weekly resistance',
                'emotion': 'Confident',
                'execution_rating': 5,
                'screenshot': img4,
                'notes': 'Classic weekend manipulation sweep into key demand zone. Massive R:R achieved (over 2.3R).',
            },
            {
                'ticker': 'AMD',
                'status': 'CLOSED',
                'entry_date': now - timedelta(days=6, hours=2),
                'exit_date': now - timedelta(days=6, hours=1),
                'quantity': Decimal('70.0000'),
                'entry_price': Decimal('156.0000'),
                'target_price': Decimal('164.0000'),
                'stop_loss': Decimal('153.0000'),
                'exit_price': Decimal('152.9000'),
                'commission': Decimal('1.80'),
                'setup': 'Opening Range Breakout',
                'entry_trigger': '15m High Breakout',
                'emotion': 'FOMO',
                'exit_trigger': 'Stop Loss Hit',
                'execution_rating': 3,
                'screenshot': img6,
                'notes': 'Chased the candle high instead of waiting for the retest. Good reminder to wait for retest confirmations.',
            },
            {
                'ticker': 'MSFT',
                'status': 'CLOSED',
                'entry_date': now - timedelta(days=4, hours=6),
                'exit_date': now - timedelta(days=4, hours=2),
                'quantity': Decimal('35.0000'),
                'entry_price': Decimal('435.0000'),
                'target_price': Decimal('448.0000'),
                'stop_loss': Decimal('429.0000'),
                'exit_price': Decimal('447.0000'),
                'commission': Decimal('1.50'),
                'setup': 'Cup and Handle',
                'entry_trigger': 'Consolidation breakout above neckline',
                'exit_trigger': 'Target 1 hit, locked in gains',
                'emotion': 'Disciplined',
                'execution_rating': 5,
                'screenshot': img5,
                'notes': 'Super clean multi-day base pattern on the 1-hour chart. Perfect execution according to playbook.',
            },
            {
                'ticker': 'META',
                'status': 'CLOSED',
                'entry_date': now - timedelta(days=3, hours=5),
                'exit_date': now - timedelta(days=3, hours=1),
                'quantity': Decimal('25.0000'),
                'entry_price': Decimal('510.0000'),
                'target_price': Decimal('530.0000'),
                'stop_loss': Decimal('502.0000'),
                'exit_price': Decimal('526.4000'),
                'commission': Decimal('1.20'),
                'setup': 'Trend Following Pullback',
                'entry_trigger': '50 EMA Touch & Rebound',
                'exit_trigger': 'Manual exit before market close',
                'emotion': 'Calm',
                'execution_rating': 5,
                'notes': 'Strength in Magnificent 7. Followed trend cleanly.',
            },
            {
                'ticker': 'AMZN',
                'status': 'CANCELLED',
                'entry_date': now - timedelta(days=2, hours=3),
                'quantity': Decimal('50.0000'),
                'entry_price': Decimal('188.0000'),
                'target_price': Decimal('198.0000'),
                'stop_loss': Decimal('184.0000'),
                'setup': 'Support Bounce',
                'entry_trigger': 'Limit Order at Key Support $188.00',
                'exit_trigger': 'Order Cancelled — Price front-ran entry level',
                'emotion': 'Disciplined',
                'execution_rating': 4,
                'notes': 'Placed limit order at $188.00 support. Price turned around at $188.40 and rallied to target. Good plan, no FOMO chasing.',
            },
            {
                'ticker': 'GOOGL',
                'status': 'OPEN',
                'entry_date': now - timedelta(hours=5),
                'quantity': Decimal('40.0000'),
                'entry_price': Decimal('168.5000'),
                'target_price': Decimal('178.0000'),
                'stop_loss': Decimal('165.0000'),
                'commission': Decimal('1.00'),
                'setup': 'Daily S/R Flip',
                'entry_trigger': 'Retest and hold of previous resistance turning support',
                'emotion': 'Confident',
                'execution_rating': 5,
                'notes': 'Position currently running with stop moved near break-even. Watching tech sector momentum.',
            }
        ]

        for item in sample_trades_data:
            Trade.objects.create(user=user, **item)

        self.stdout.write(self.style.SUCCESS(f"Successfully seeded {len(sample_trades_data)} sample trades for user '{username}'!"))
