import 'dart:async';

import 'package:flutter/material.dart';

/// Pantalla de marca estática. Sin partículas, zoom, fundidos ni rebotes.
class GlassStartupGate extends StatefulWidget {
  const GlassStartupGate({super.key, required this.child});

  final Widget child;

  @override
  State<GlassStartupGate> createState() => _GlassStartupGateState();
}

class _GlassStartupGateState extends State<GlassStartupGate> {
  Timer? _exitTimer;
  bool _showSplash = true;

  @override
  void initState() {
    super.initState();
    _exitTimer = Timer(const Duration(milliseconds: 1100), () {
      if (mounted) setState(() => _showSplash = false);
    });
  }

  @override
  void dispose() {
    _exitTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        widget.child,
        if (_showSplash)
          const Positioned.fill(
            child: _StaticBrandSplash(),
          ),
      ],
    );
  }
}

class _StaticBrandSplash extends StatelessWidget {
  const _StaticBrandSplash();

  @override
  Widget build(BuildContext context) {
    return const ColoredBox(
      color: Color(0xFFF9F7FC),
      child: Center(
        child: Padding(
          padding: EdgeInsets.symmetric(horizontal: 30),
          child: Image(
            image: AssetImage('assets/eShokFixLogo.png'),
            width: 310,
            height: 230,
            fit: BoxFit.contain,
            filterQuality: FilterQuality.high,
          ),
        ),
      ),
    );
  }
}
