import 'dart:async';

import 'package:flutter/material.dart';

const _violet = Color(0xFF6C4AB6);

/// Entrada de marca sencilla: logotipo PNG completo, sin partículas ni rebotes.
class GlassStartupGate extends StatefulWidget {
  const GlassStartupGate({super.key, required this.child});

  final Widget child;

  @override
  State<GlassStartupGate> createState() => _GlassStartupGateState();
}

class _GlassStartupGateState extends State<GlassStartupGate>
    with SingleTickerProviderStateMixin {
  late final AnimationController _fade = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 480),
  )..forward();

  Timer? _exitTimer;
  bool _showSplash = true;
  bool _splashVisible = true;

  @override
  void initState() {
    super.initState();
    _exitTimer = Timer(const Duration(milliseconds: 1450), () {
      if (mounted) setState(() => _showSplash = false);
    });
  }

  @override
  void dispose() {
    _exitTimer?.cancel();
    _fade.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        widget.child,
        if (_splashVisible)
          Positioned.fill(
            child: IgnorePointer(
              ignoring: !_showSplash,
              child: AnimatedOpacity(
                opacity: _showSplash ? 1 : 0,
                duration: const Duration(milliseconds: 360),
                curve: Curves.easeOut,
                onEnd: () {
                  if (!_showSplash && _splashVisible && mounted) {
                    setState(() => _splashVisible = false);
                  }
                },
                child: _StartupSplash(animation: _fade),
              ),
            ),
          ),
      ],
    );
  }
}

class _StartupSplash extends StatelessWidget {
  const _StartupSplash({required this.animation});

  final Animation<double> animation;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: const Color(0xFFF9F7FC),
      child: Center(
        child: FadeTransition(
          opacity: CurvedAnimation(
            parent: animation,
            curve: Curves.easeOutCubic,
          ),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 30),
            child: Image.asset(
              'assets/eShokFixLogo.png',
              width: 310,
              height: 230,
              fit: BoxFit.contain,
              filterQuality: FilterQuality.high,
              errorBuilder: (_, __, ___) => const Icon(
                Icons.handyman_rounded,
                color: _violet,
                size: 76,
              ),
            ),
          ),
        ),
      ),
    );
  }
}
