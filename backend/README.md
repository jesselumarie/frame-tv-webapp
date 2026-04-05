# Frame TV Web Controller - Backend

## 2025 Frame TV Compatibility Status

### Issue Summary
The **2025 Samsung Frame TV (Model: QN65LS03FAFXZA)** does not respond to WebSocket art API requests used by the `samsungtvws` library. This affects:
- Art collection retrieval (`get_art_list`)
- Thumbnail downloads (`get_thumbnail_list`)
- Art mode status queries

### Technical Details

**Affected Model:**
- Model: QN65LS03FAFXZA (2025 Frame TV)
- Firmware: T-PTMFAKUC-0090-1130.3
- Production Date: 7/24/2025

**Library Tested:**
- `samsungtvws` v3.0.5 (NickWaterton fork)
- Supports 2021-2024 Frame TVs but **NOT 2025 models**

**Observed Behavior:**
1. WebSocket connection establishes successfully (`ms.channel.connect`)
2. Art API requests sent but TV never responds
3. Requests timeout after 60 seconds (now optimized to 10s)
4. Pattern occurs regardless of TV power state (on/standby/art mode)

### Current Solution: Placeholder Thumbnails

The backend now automatically returns **placeholder thumbnails** when the TV doesn't provide real ones:
- 400x300 JPEG images
- Dark gray background with border
- Shows image ID and "(Thumbnail unavailable)" text
- Loads in ~5 seconds instead of failing

### Code Changes

**Modified Files:**
- `frame_tv_service.py`:
  - Added `_generate_placeholder_thumbnail()` method
  - Reduced WebSocket timeout from 60s to 10s
  - Reduced retry attempts for faster fallback
  - Returns placeholder when all download methods fail

### Future Improvements

To add full 2025 Frame TV support, one of these approaches is needed:

1. **Reverse Engineer the Protocol:**
   - Capture traffic from Samsung's official SmartThings app
   - Identify new authentication or API changes in 2025 models

2. **Alternative APIs:**
   - Investigate if REST API endpoints exist for 2025 models
   - Check for new WebSocket channels or protocols

3. **Library Updates:**
   - Wait for `samsungtvws` library to add 2025 support
   - Contribute findings to the library maintainers

4. **Hybrid Approach:**
   - Keep placeholder thumbnails for unknown images
   - Add manual upload capability for custom art

### Testing

To test thumbnail functionality:
```bash
# Start backend
python3 main.py

# Connect to TV
curl -X POST http://localhost:8000/tv/connect

# Request thumbnail (will return placeholder for 2025 TV)
curl http://localhost:8000/art/thumbnail/SAM-1001 -o thumbnail.jpg

# View placeholder
file thumbnail.jpg  # Should show: JPEG image data, 400x300
```

### Known Issues

- Art collection always returns 2 fallback images on 2025 TV
- Cannot retrieve actual TV art thumbnails
- Cannot detect which art is currently displayed
- Upload functionality not yet implemented

---

**Last Updated:** 2025-12-29
**Status:** Placeholder thumbnails working, waiting for 2025 TV API documentation
