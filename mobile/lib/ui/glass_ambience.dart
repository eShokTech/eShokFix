import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';

const _violet = Color(0xFF6C4AB6);
const _lilac = Color(0xFFE0C6F5);
const _paleLilac = Color(0xFFB88BDC);

/// Shared visual language for the mobile app: a calm lilac glow and
/// twelve slow fireflies, keeping the logo itself perfectly still.
class FireflyOverlay extends StatefulWidget {
  const FireflyOverlay({super.key, required this.child});
  final Widget child;

  @override
  State<FireflyOverlay> createState() => _FireflyOverlayState();
}

class _FireflyOverlayState extends State<FireflyOverlay>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 22),
  )..repeat();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Stack(
        fit: StackFit.expand,
        children: [
          widget.child,
          IgnorePointer(
            child: RepaintBoundary(
              child: AnimatedBuilder(
                animation: _controller,
                builder: (_, __) => CustomPaint(
                  painter: _FireflyPainter(
                    progress: _controller.value,
                    opacity: 0.24,
                    keepToEdges: true,
                  ),
                ),
              ),
            ),
          ),
        ],
      );
}

/// Holds the app behind the short branded entrance animation.
class GlassStartupGate extends StatefulWidget {
  const GlassStartupGate({super.key, required this.child});
  final Widget child;

  @override
  State<GlassStartupGate> createState() => _GlassStartupGateState();
}

class _GlassStartupGateState extends State<GlassStartupGate>
    with SingleTickerProviderStateMixin {
  late final AnimationController _entrance = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 850),
  )..forward();
  Timer? _exitTimer;
  bool _showSplash = true;
  bool _splashVisible = true;

  @override
  void initState() {
    super.initState();
    _exitTimer = Timer(const Duration(milliseconds: 2450), () {
      if (mounted) setState(() => _showSplash = false);
    });
  }

  @override
  void dispose() {
    _exitTimer?.cancel();
    _entrance.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Stack(
        fit: StackFit.expand,
        children: [
          widget.child,
          if (_splashVisible)
            Positioned.fill(
              child: IgnorePointer(
                ignoring: !_showSplash,
                child: AnimatedOpacity(
                opacity: _showSplash ? 1 : 0,
                duration: const Duration(milliseconds: 520),
                curve: Curves.easeOutCubic,
                onEnd: () {
                  if (!_showSplash && _splashVisible && mounted) {
                    setState(() => _splashVisible = false);
                  }
                },
                child: _StartupSplash(animation: _entrance),
                ),
              ),
            ),
        ],
      );
}

class _StartupSplash extends StatelessWidget {
  const _StartupSplash({required this.animation});
  final Animation<double> animation;

  @override
  Widget build(BuildContext context) {
    final size = MediaQuery.sizeOf(context);
    return Material(
      color: const Color(0xFFF9F7FC),
      child: Stack(
        fit: StackFit.expand,
        children: [
          Center(
            child: AnimatedBuilder(
              animation: animation,
              builder: (_, __) {
                final t = Curves.easeOutCubic.transform(animation.value);
                return Opacity(
                  opacity: t,
                  child: Transform.translate(
                    offset: Offset(0, 12 * (1 - t)),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        SizedBox(
                          width: math.min(size.width * 0.56, 220),
                          height: math.min(size.width * 0.56, 220),
                          child: Stack(
                            alignment: Alignment.center,
                            children: [
                              Container(
                                decoration: BoxDecoration(
                                  shape: BoxShape.circle,
                                  boxShadow: [
                                    BoxShadow(
                                      color: _violet.withValues(alpha: 0.13 + 0.09 * math.sin(animation.value * math.pi)),
                                      blurRadius: 58,
                                      spreadRadius: 12,
                                    ),
                                  ],
                                ),
                              ),
                              // Deliberately no scale transform on the official logo.
                              Image.asset(
                                'assets/eShokFixLogo.png',
                                fit: BoxFit.contain,
                                errorBuilder: (_, __, ___) => const Icon(
                                  Icons.handyman_rounded,
                                  color: _violet,
                                  size: 92,
                                ),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 26),
                        const Text(
                          'eShokFix',
                          style: TextStyle(
                            color: Color(0xFF282333),
                            fontSize: 30,
                            fontWeight: FontWeight.w800,
                            letterSpacing: -0.8,
                          ),
                        ),
                        const SizedBox(height: 7),
                        const Text(
                          'Tu taller, contigo.',
                          style: TextStyle(
                            color: Color(0xFF817A8D),
                            fontSize: 14,
                            letterSpacing: 0.3,
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _FireflyPainter extends CustomPainter {
  const _FireflyPainter({
    required this.progress,
    required this.opacity,
    this.keepToEdges = false,
  });

  final double progress;
  final double opacity;
  final bool keepToEdges;

  @override
  void paint(Canvas canvas, Size size) {
    if (size.isEmpty) return;
    final shortest = math.min(size.width, size.height);
    final colors = <Color>[
      Colors.white,
      _lilac,
      _paleLilac,
    ];
    for (var i = 0; i < 12; i++) {
      final seed = i * 2.399963229728653;
      final orbit = shortest * (0.27 + (i % 4) * 0.055);
      final angle = seed + progress * math.pi * 2 * (0.45 + (i % 3) * 0.12);
      final breathing = 1 + 0.075 * math.sin(progress * math.pi * 4 + i);
      final x = size.width / 2 + math.cos(angle) * orbit * breathing;
      final y = size.height / 2 +
          math.sin(angle) * orbit * 0.72 * breathing;
      final normalizedX = x / size.width;
      final normalizedY = y / size.height;
      if (keepToEdges &&
          normalizedX > 0.18 &&
          normalizedX < 0.82 &&
          normalizedY > 0.18 &&
          normalizedY < 0.82) {
        continue;
      }
      final pulse = 0.55 + 0.45 * math.sin(progress * math.pi * 8 + i * 1.7);
      final radius = 1.5 + (i % 3) * 0.65;
      final color = colors[i % colors.length].withValues(
        alpha: opacity * (0.48 + pulse * 0.52),
      );
      final glow = Paint()
        ..color = color.withValues(alpha: color.a * 0.35)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 5);
      final dot = Paint()..color = color;
      canvas.drawCircle(Offset(x, y), radius * 2.8, glow);
      canvas.drawCircle(Offset(x, y), radius, dot);
    }
  }

  @override
  bool shouldRepaint(covariant _FireflyPainter oldDelegate) =>
      oldDelegate.progress != progress ||
      oldDelegate.opacity != opacity ||
      oldDelegate.keepToEdges != keepToEdges;
}
