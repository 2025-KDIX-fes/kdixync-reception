# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

KDIXync Registration Console is a PySide6 desktop application for managing event visitor groups. It interfaces with the KDIXync API to handle group registration, NFC card assignment, group status management (registered/waiting/called/entered/completed), and venue entry processing.

**Language**: Python 3.10+
**Framework**: PySide6 (Qt6)
**Architecture**: Desktop GUI application with REST API client

## Development Commands

### Running the Application

```bash
# Primary method
python main.py

# Alternative method
python -m src.ui_main
```

### Installing Dependencies

```bash
pip install -r requirements.txt
```

**Note**: The `pyscard` library requires PC/SC smart card drivers. On macOS, these are built-in. On Linux, install `pcscd`. On Windows, install appropriate drivers for your NFC reader.

### Configuration

- GUI: Menu bar → 設定 → API設定
- Config file: `~/.kdixync_config.json`
- Environment variables: `KDIXYNC_API_BASE`, `KDIXYNC_API_KEY`

Configuration includes:
- API base URL and API key
- Location (lobby/E101)
- NFC auto-read toggle (enable/disable)

## Architecture

### Core Components

**Entry Point**: [main.py](main.py) → imports and runs `src.ui_main.run_app()`

**Data Layer** ([src/models.py](src/models.py)):
- Pydantic models for type-safe API responses
- `VisitorGroup`: Main data model with group info and game play status
- `GroupStatus`: Literal type for state management (registered/waiting/called/entered/completed/skipped/canceled)
- All models use Pydantic's validation

**API Client** ([src/api.py](src/api.py)):
- `KdiXyncApiClient`: Synchronous httpx-based HTTP client
- Endpoints: list_groups, get_group, update_group, assign_card, find_by_nfc, skip_group, restore_group, enter_venue
- Uses TypeAdapter for Pydantic validation
- Authentication via `X-API-Key` header

**Configuration** ([src/config.py](src/config.py)):
- JSON-based config stored in `~/.kdixync_config.json`
- Manages: api_base_url, api_key, location (lobby/E101), nfc_enabled
- `load_config()` / `save_config()` functions

**NFC Reader** ([src/nfc_reader.py](src/nfc_reader.py)):
- `NFCReader`: Thread-based NFC card reader using pyscard
- Supports ACR122U and compatible PC/SC readers
- Implements cooldown mechanism (3 seconds) to prevent duplicate reads
- Callback-based architecture for card detection events

**UI Layer** ([src/ui_main.py](src/ui_main.py)):
- `MainWindow`: Main application window with QTabWidget for status filtering
- `GroupsTableModel`: Custom QAbstractTableModel for displaying group data
- `SettingsDialog`: API configuration dialog
- Auto-reload timer (30-second interval)
- Location-based feature control (lobby vs E101)

### UI Architecture Details

**State Management**:
- Current tab determines which group status is displayed
- Pagination handled via API (page/limit/totalPages)
- Search supports two modes: API-based (name) and client-side filtering (queue number)

**Data Flow**:
1. User selects tab → `_on_tab_changed()` → `_reload_current()`
2. `_reload_current()` calls API → updates model → refreshes table
3. Row selection → `_on_selection_changed()` → updates detail panel and action buttons
4. Action buttons (assign/skip/restore) → confirmation dialog → API call → reload

**Location-Based Feature Control**:
- **lobby**: Only skip/restore operations enabled
- **E101**: Only NFC card assignment enabled
- See `_update_action_buttons()` in [src/ui_main.py](src/ui_main.py:385-409)

### Key Patterns

**API Response Handling**:
All API methods return Pydantic models (GroupListResponse, SingleGroupResponse, ApiResponse). Parse using `TypeAdapter(Model).validate_python(data)`.

**Error Handling**:
- API errors raise httpx exceptions
- UI catches exceptions and shows QMessageBox dialogs
- No retry logic currently implemented

**Synchronous Operations**:
Despite qasync being in requirements.txt, the application uses synchronous httpx.Client. All API calls block the UI thread.

## Important Implementation Notes

### NFC Card Assignment with Venue Entry

When assigning NFC cards ([src/ui_main.py](src/ui_main.py:457-524)):
- If group status is "called", checkbox for simultaneous venue entry is enabled by default
- Workflow: assign_card() → optional enter_venue() → reload
- Both operations must succeed independently

### Group Status Transitions

Valid transitions managed by backend API:
- registered → waiting → called → entered → completed
- called → skipped (via skip_group)
- skipped → called (via restore_group)

### Auto-Reload Behavior

QTimer triggers `_reload_current()` every 30 seconds. This refreshes the current tab's data without changing selection or page.

### Table Sorting

Tables have sorting enabled (`tv.setSortingEnabled(True)`). The `GroupsTableModel.sort()` method handles intelligent sorting by detecting numeric vs string columns.

### NFC Card Auto-Input

When NFC auto-read is enabled (Settings → API設定):
1. NFCReader runs in a background thread polling for cards
2. Card detected → callback fires → `QMetaObject.invokeMethod` marshals to GUI thread
3. Check if group is selected; if not, show warning
4. Show confirmation dialog with card UID and group info
5. If status is "called", automatically trigger venue entry after card assignment
6. Cooldown mechanism prevents duplicate reads within 3 seconds
7. `nfc_dialog_open` flag prevents concurrent dialogs

**Thread Safety**: The `_on_nfc_card_detected()` callback uses `QMetaObject.invokeMethod` with `Qt.QueuedConnection` to safely transfer execution from the NFC reader thread to the GUI thread.

## API Integration

The app uses the following KDIXync API v1 endpoints (see [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) for details):

- `GET /groups` - List groups with pagination, status filtering, search
- `GET /groups/{id}` - Get group details
- `PUT /groups/{id}` - Update group
- `POST /groups/{id}/assign-card` - Assign NFC card
- `GET /groups/nfc/{nfc_card_idm}` - Find group by NFC
- `POST /groups/{id}/skip` - Skip group (called → skipped)
- `POST /groups/{id}/restore` - Restore group (skipped → called)
- `POST /venue/enter` - Enter venue (called → entered)

All endpoints require `X-API-Key` header for authentication.

## Migration Context

This project was migrated from React Native to PySide6. The git history shows:
- Initial React Native setup (commit c9f2c86)
- Complete migration to PySide6 desktop app (commit bb07c64)

Old React Native code may still exist in git history but is not relevant to current implementation.
