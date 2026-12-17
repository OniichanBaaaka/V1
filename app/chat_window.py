"""User initiated, OpenAI-compatible SSE chat, separate from Codex monitoring."""
from collections import deque
import copy
import json
import time
import uuid
from typing import Any
from pathlib import Path
from PySide6.QtCore import Qt,Signal,QTimer,QUrl
from PySide6.QtGui import QTextCursor,QDesktopServices
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QComboBox,QPushButton,
    QPlainTextEdit,QLabel,QCheckBox,QMessageBox,QDialog,QFormLayout,QLineEdit,QSpinBox,QStackedWidget,QScrollArea,QMenu)
from desktop_core import atomic_json
from choice_controls import ChoiceCombo as QComboBox
from number_controls import IntegerField as QSpinBox
from inline_confirmation import InlineConfirmation
from chat_config import (CHAT_DEFAULT,load_chat_config,save_chat_config,load_provider_key,
    provider_key_present,clear_provider_key,delete_chat_provider)
from chat_protocol import ProviderValidationError,normalize_provider,endpoint_for
from i18n import tr

def load_json(path,default):
    try:return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError,ValueError):return copy.deepcopy(default)

def trim_messages(messages,count,chars):
    result=[];total=0
    for message in reversed(messages[-max(1,count):]):
        text=str(message.get('content',''))
        if total+len(text)>chars:
            if not result:result.append(dict(role=message['role'],content=text[-chars:]))
            break
        result.append(dict(role=message['role'],content=text));total+=len(text)
    result.reverse()
    while len(result)>1 and result[0]['role']=='assistant':result.pop(0)
    return result

class SessionStore:
    def __init__(self,root,character):
        self.path=Path(root)/('sessions-'+__import__('hashlib').sha256(character.encode()).hexdigest()[:16]+'.json')
        self.sessions=load_json(self.path,[])
        if not isinstance(self.sessions,list):self.sessions=[]
    def save(self):atomic_json(self.path,self.sessions)
    def new(self):
        session=dict(id=uuid.uuid4().hex,title=tr('新对话'),messages=[],at=time.time())
        self.sessions.insert(0,session);self.save();return session

from chat_transport import ChatStream

class ProviderDialog(QDialog):
    def __init__(self,root,parent=None,embedded=False):
        super().__init__(parent,Qt.WindowType.Widget if embedded else Qt.WindowType.Dialog);self.root=Path(root);self.path=self.root/'chat.json'
        if embedded:
            self.setWindowFlags(Qt.WindowType.Widget);self.setObjectName('provider_settings');self.setStyleSheet('QWidget#provider_settings{background:#f5f2f7;}')
        self.load_error=''
        try:self.config=load_chat_config(self.root)
        except OSError as error:self.config=copy.deepcopy(CHAT_DEFAULT);self.load_error=str(error)
        self.drafts={};self.current=None;self.mutation_buttons=[]
        self.setWindowTitle(tr('白龙 · 模型服务'));self.resize(530,550);layout=QVBoxLayout(self)
        row=QHBoxLayout();self.select=QComboBox();row.addWidget(self.select,1)
        for title,slot in [(tr('添加'),self.add),(tr('删除'),self.remove)]:
            b=QPushButton(title);b.clicked.connect(slot);row.addWidget(b)
            self.mutation_buttons.append(b)
            if title==tr('删除'):b.setProperty('role','danger')
        layout.addLayout(row);self.confirmation=InlineConfirmation();layout.addWidget(self.confirmation)
        self.status=QLabel(tr('切换服务保留草稿；保存后生效，但不代表已验证连通。删除和清密钥需单独确认。'));self.status.setTextFormat(Qt.TextFormat.PlainText);self.status.setWordWrap(True);layout.addWidget(self.status)
        form=QFormLayout();layout.addLayout(form)
        self.fields={}
        for key,title in [('name',tr('服务名称')),('base_url',tr('Chat Completions 地址')),('model',tr('模型名称')),('key',tr('API密钥'))]:
            w=QLineEdit();self.fields[key]=w
            if key=='key':w.setEchoMode(QLineEdit.EchoMode.Password);w.setPlaceholderText(tr('留空保留；输入新密钥可替换'))
            if key=='base_url':w.setPlaceholderText(tr('服务方给出的基础地址（如含 /v1）或完整端点'))
            form.addRow(title,w)
        self.endpoint=QLabel();self.endpoint.setTextFormat(Qt.TextFormat.PlainText);self.endpoint.setWordWrap(True);self.endpoint.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);form.addRow(tr('实际请求地址'),self.endpoint)
        self.key_status=QLabel();self.key_status.setTextFormat(Qt.TextFormat.PlainText);self.key_status.setWordWrap(True);form.addRow('',self.key_status)
        self.fields['base_url'].textChanged.connect(self.update_endpoint)
        self.fields['key'].textChanged.connect(self.update_key_status)
        self.timeout=QSpinBox();self.timeout.setRange(5,600);form.addRow(tr('超时（秒）'),self.timeout)
        current_prompt=self.config.get('system_prompt',CHAT_DEFAULT['system_prompt'])
        self.prompt=QPlainTextEdit();self.prompt.setPlainText(tr(current_prompt) if current_prompt==CHAT_DEFAULT['system_prompt'] else current_prompt);form.addRow(tr('角色系统提示词'),self.prompt)
        self.count=QSpinBox();self.count.setRange(2,200);self.count.setValue(self.config.get('history_messages',40));form.addRow(tr('历史消息上限'),self.count)
        self.chars=QSpinBox();self.chars.setRange(1000,200000);self.chars.setSingleStep(1000);self.chars.setValue(self.config.get('history_chars',24000));form.addRow(tr('历史字符上限'),self.chars)
        note=QLabel(tr('仅支持 Chat Completions；不支持 Responses 或 Anthropic 原生接口。\n仅主动发送时请求服务，Codex 会话不会自动发送。\n密钥使用当前 Windows 用户的 DPAPI 加密保存；本地免密服务可留空。'))
        note.setWordWrap(True);note.setStyleSheet('font-size:11px;color:#706879;');layout.addWidget(note)
        row=QHBoxLayout();save=QPushButton(tr('保存并设为当前服务'));save.setProperty('role','primary');save.clicked.connect(self.save);row.addWidget(save)
        clear=QPushButton(tr('清除此服务密钥'));clear.setProperty('role','danger');clear.clicked.connect(self.clear_key);row.addWidget(clear);layout.addLayout(row)
        self.mutation_buttons.extend((save,clear))
        self.recovery=QPushButton(tr('打开配置目录'));self.recovery.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.root))));layout.addWidget(self.recovery);self.recovery.hide()
        if embedded:
            back=QPushButton(tr('返回聊天（保留未保存输入）'));back.clicked.connect(self.reject);layout.addWidget(back)
        self.select.currentIndexChanged.connect(self.change);self.reload()
        if self.load_error:self.block_writes(self.load_error)
        for button in self.findChildren(QPushButton):button.setAutoDefault(False)
        from PySide6.QtGui import QShortcut,QKeySequence
        self.save_shortcut=QShortcut(QKeySequence('Ctrl+S'),self);self.save_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut);self.save_shortcut.activated.connect(self.save)
    def block_writes(self,message):
        self.load_error=message
        self.status.setText(tr('无法安全读取聊天配置或凭据：')+message+tr(' 原文件已保留，暂停保存、删除及清密钥。请先备份配置目录，修复文件或恢复备份后重启桌宠。'))
        self.recovery.show()
        for button in self.mutation_buttons:button.setEnabled(False)
    def update_endpoint(self):
        try:self.endpoint.setText(endpoint_for({'base_url':self.fields['base_url'].text()}))
        except ProviderValidationError as error:self.endpoint.setText(tr(str(error)))
    def update_key_status(self):
        if self.fields['key'].text():self.key_status.setText(tr('新密钥待保存；不会显示已保存密钥。'));return
        if self.load_error:self.key_status.setText(tr('暂时无法读取已保存密钥状态。'));return
        try:present=provider_key_present(self.root,self.current or {'id':''})
        except OSError as error:self.key_status.setText(tr('凭据文件不可读取，原文件已保留。'));self.block_writes(str(error));return
        self.key_status.setText(tr('已保存密钥 · 留空保留') if present else tr('未保存密钥 · 本地免密服务可留空'))
    def validation_failed(self,error):
        self.status.setText(tr(str(error))+tr(' 配置尚未保存。'))
        field=self.timeout if error.field=='timeout' else self.fields.get(error.field)
        if field:field.setFocus();field.selectAll()
    def reload(self):
        self.current=None
        self.select.blockSignals(True);self.select.clear()
        for p in self.config.get('providers',[]):self.select.addItem(p.get('name',tr('未命名')),p['id'])
        idx=self.select.findData(self.config.get('active'));self.select.setCurrentIndex(max(0,idx));self.select.blockSignals(False);self.change()
    def change(self):
        self.confirmation.cancel()
        if self.current:self.drafts[self.current['id']]={**{key:w.text() for key,w in self.fields.items()},'timeout':self.timeout.value()}
        self.current=next((p for p in self.config.get('providers',[]) if p['id']==self.select.currentData()),None)
        values=self.drafts.get(self.current['id'],self.current) if self.current else {}
        for k,w in self.fields.items():w.setText(values.get(k,''))
        self.timeout.setValue(values.get('timeout',90))
        self.update_endpoint();self.update_key_status()
    def add(self):
        if self.load_error:return
        if self.current:self.drafts[self.current['id']]={**{key:w.text() for key,w in self.fields.items()},'timeout':self.timeout.value()}
        self.config.setdefault('providers',[]).append(dict(id=uuid.uuid4().hex,name=tr('新服务'),base_url='',model='',timeout=90))
        self.config['active']=self.config['providers'][-1]['id'];self.reload()
    def remove(self):
        if self.load_error or not self.current:return
        key=self.current['id'];name=self.fields['name'].text().strip() or self.current.get('name',tr('未命名服务'))
        self.confirmation.request(tr(f'删除服务“{name}”及其已保存的密钥？聊天记录会保留。'),lambda:self.remove_confirmed(key))
    def remove_confirmed(self,key):
        if self.load_error:return
        try:candidate,warning=delete_chat_provider(self.root,self.config,key)
        except OSError as error:self.status.setText(tr('服务删除未提交，原配置仍有效。')+str(error));return
        self.config=candidate;self.drafts.pop(key,None);self.reload()
        self.status.setText(tr('服务已删除；聊天记录保留。')+warning)
    def clear_key(self):
        if self.load_error or not self.current:return
        key=self.current['id'];name=self.fields['name'].text().strip() or self.current.get('name',tr('未命名服务'))
        self.confirmation.request(tr(f'清除服务“{name}”的密钥？下次发送前需要重新填写。'),lambda:self.clear_key_confirmed(key),tr('确认清除密钥'))
    def clear_key_confirmed(self,key):
        if self.load_error:return
        try:committed,warning=clear_provider_key(self.root,key)
        except OSError as error:self.status.setText(tr('密钥清除未提交，原配置仍有效。')+str(error));return
        # Only credential references change here; editing fields remain drafts.
        saved=next((p for p in committed['providers'] if p['id']==key),{})
        for provider in self.config['providers']:
            if provider['id']==key:provider['credential_id']=saved.get('credential_id','')
        if key in self.drafts:self.drafts[key]['key']=''
        if self.current and self.current['id']==key:self.fields['key'].clear();self.fields['key'].setPlaceholderText(tr('已清除密钥，请重新填写'))
        self.update_key_status();self.status.setText(tr('密钥已清除，其他输入尚未保存。')+warning)
    def reject(self):
        self.confirmation.cancel();super().reject()
    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape and self.confirmation.callback is not None:
            self.confirmation.cancel();event.accept();return
        super().keyPressEvent(event)
    def save(self):
        if self.load_error:return
        entered={key:w.text().strip() for key,w in self.fields.items()};timeout=self.timeout.value()
        try:normalized=normalize_provider({key:value for key,value in entered.items() if key!='key'}|{'timeout':timeout})
        except ProviderValidationError as error:self.validation_failed(error);return
        if not self.current:
            self.add()
            for key,value in entered.items():self.fields[key].setText(value)
            self.timeout.setValue(timeout)
        if not self.current:return
        candidate=copy.deepcopy(self.config)
        current=next(p for p in candidate['providers'] if p['id']==self.current['id'])
        current.update(normalized)
        try:
            candidate.update(active=current['id'],system_prompt=self.prompt.toPlainText(),history_messages=self.count.value(),history_chars=self.chars.value())
            self.config=save_chat_config(self.root,candidate,current['id'],entered['key'])
            self.drafts.pop(current['id'],None);self.reload();self.status.setText(tr('配置已保存；尚未验证连通，请主动发送消息验证。'));self.accept()
        except OSError as error:self.status.setText(tr('服务配置未提交；输入已保留。')+str(error))

class ChatInput(QPlainTextEdit):
    send=Signal()
    def __init__(self,parent=None):
        super().__init__(parent)
        self._placeholder=''
        self._composing=False
        self.textChanged.connect(self._update_placeholder)
    def setPlaceholderText(self,text):
        self._placeholder=text
        self._update_placeholder()
    def placeholderText(self):
        return self._placeholder
    def _update_placeholder(self):
        should_hide=self._composing or bool(self.toPlainText())
        target='' if should_hide else self._placeholder
        if super().placeholderText()!=target:
            super().setPlaceholderText(target)
            self.viewport().update()
    def inputMethodEvent(self,event):
        self._composing=bool(event.preeditString())
        self._update_placeholder()
        super().inputMethodEvent(event)
        self._composing=bool(event.preeditString())
        self._update_placeholder()
    def keyPressEvent(self,event):
        if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter) and not event.modifiers()&Qt.KeyboardModifier.ShiftModifier:
            self.send.emit();event.accept()
        else:
            super().keyPressEvent(event)
            self._update_placeholder()

class ChatWindow(QWidget):
    session: dict[str, Any]
    def __init__(self,pet,root,embedded=False):
        super().__init__(pet,Qt.WindowType.Widget if embedded else Qt.WindowType.Window);self.pet=pet;self.embedded=embedded;self.root=Path(root);self.character=str(pet.settings.get('character','builtin'))
        self.store=SessionStore(root,self.character);self.session=self.store.sessions[0] if self.store.sessions else self.store.new()
        self.stream=None;self.partial='';self.busy=False;self.provider_dialog=None
        self._stream_pending=[];self._typewriter_queue=deque();self._rendered_text='';self._rendered_session=None
        self.stream_timer=QTimer(self);self.stream_timer.setSingleShot(True);self.stream_timer.setInterval(16);self.stream_timer.timeout.connect(self.flush_stream)
        self.setWindowTitle(tr('和白龙聊天'));self.resize(580,650)
        outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0);self.pages=QStackedWidget();outer.addWidget(self.pages)
        self.chat_body=QWidget();self.pages.addWidget(self.chat_body);layout=QVBoxLayout(self.chat_body)
        row=QHBoxLayout();self.sessions=QComboBox();row.addWidget(self.sessions,1)
        for title,slot in [(tr('新建'),self.new),(tr('聊天服务'),self.provider)]:
            b=QPushButton(title);b.clicked.connect(slot);row.addWidget(b)
        manage=QPushButton(tr('管理'));menu=QMenu(manage)
        for title,slot in [(tr('清空当前会话…'),self.clear),(tr('删除当前会话…'),self.delete)]:
            menu.addAction(title,lambda checked=False,s=slot:QTimer.singleShot(0,self,s))
        manage.setMenu(menu);row.addWidget(manage)
        layout.addLayout(row);self.sessions.currentIndexChanged.connect(self.switch)
        self.confirmation=InlineConfirmation();layout.addWidget(self.confirmation)
        self.transcript=QPlainTextEdit();self.transcript.setReadOnly(True);layout.addWidget(self.transcript,1)
        self.status=QLabel(tr('这里是与白龙的对话；Codex 进度可切换到状态页查看。'));self.status.setTextFormat(Qt.TextFormat.PlainText);self.status.setWordWrap(True);layout.addWidget(self.status)
        self.input=ChatInput();self.input.setMaximumHeight(110);self.input.setPlaceholderText(tr('Enter 发送，Shift+Enter 换行'));self.input.send.connect(self.send);layout.addWidget(self.input)
        row=QHBoxLayout();self.send_button=QPushButton(tr('发送'));self.send_button.setProperty('role','primary');self.send_button.clicked.connect(self.send);row.addWidget(self.send_button)
        self.stop_button=QPushButton(tr('停止'));self.stop_button.clicked.connect(self.stop);row.addWidget(self.stop_button)
        self.retry_button=QPushButton(tr('重试上条'));self.retry_button.clicked.connect(self.retry);row.addWidget(self.retry_button)
        self.follow=QCheckBox(tr('跟随桌宠'));self.follow.setChecked(pet.settings.get('chat_follow',False));self.follow.toggled.connect(self.save_follow);row.addWidget(self.follow);layout.addLayout(row)
        if embedded:self.follow.hide()
        self.reload();self.follow_timer=QTimer(self);self.follow_timer.timeout.connect(self.follow_pet)
        if not embedded:self.follow_timer.start(250)
    def save_follow(self,value):self.pet.settings['chat_follow']=value;self.pet.save_settings()
    def follow_pet(self):
        if not self.isVisible() or self.isMinimized() or not self.follow.isChecked():return
        screen=__import__('PySide6.QtWidgets',fromlist=['QApplication']).QApplication.screenAt(self.pet.frameGeometry().center())
        if not screen:return
        a=screen.availableGeometry();x=self.pet.x()-self.width()-12
        if x<a.left():x=self.pet.x()+self.pet.width()+12
        self.move(max(a.left(),min(x,a.right()-self.width()+1)),max(a.top(),min(self.pet.y(),a.bottom()-self.height()+1)))
    def reload(self):
        self.sessions.blockSignals(True);self.sessions.clear()
        for s in self.store.sessions:self.sessions.addItem(s['title'],s['id'])
        self.sessions.setCurrentIndex(self.sessions.findData(self.session['id']));self.sessions.blockSignals(False);self.render()
    def _replace_text(self,text):
        from performance_metrics import METRICS
        with METRICS.span('chat_document_update'):
            bar=self.transcript.verticalScrollBar();at_end=bar.value()>=bar.maximum()-10;scroll=bar.value()
            # An independent end cursor leaves the user's selection untouched.
            if self._rendered_session==self.session['id'] and text.startswith(self._rendered_text):
                suffix=text[len(self._rendered_text):]
                if suffix:
                    cursor=QTextCursor(self.transcript.document());cursor.movePosition(QTextCursor.MoveOperation.End);cursor.insertText(suffix)
                    METRICS.add('chat_append',bytes_read=len(suffix.encode('utf-8')))
            elif text!=self._rendered_text or self._rendered_session!=self.session['id']:
                self.transcript.setPlainText(text);METRICS.add('chat_full_reset')
            self._rendered_text=text;self._rendered_session=self.session['id']
            bar.setValue(bar.maximum() if at_end else scroll)
    def render(self, *args, **kwargs):
        if args or kwargs:
            return super().render(*args, **kwargs)
        self.stream_timer.stop();self._stream_pending.clear();self._typewriter_queue.clear()
        messages_raw = self.session.get('messages')
        messages_list: list[dict[str, Any]] = messages_raw if isinstance(messages_raw, list) else []
        text='\n\n'.join(((tr('我') if m.get('role')=='user' else tr('白龙')))+'：\n'+str(m.get('content') or '') for m in messages_list)
        if self.busy:text+='\n\n'+tr('白龙')+'：\n'+self.partial
        self._replace_text(text)
        self.send_button.setEnabled(not self.busy);self.retry_button.setEnabled(not self.busy);self.stop_button.setEnabled(self.busy)
    def flush_stream(self, drain_all=None):
        self.stream_timer.stop()
        if not self._typewriter_queue and not self._stream_pending:return
        if self._stream_pending:
            for s in self._stream_pending:self._typewriter_queue.extend(s)
            self._stream_pending.clear()
        if not self._typewriter_queue:return
        is_timer_tick = (self.sender() == self.stream_timer)
        if drain_all or not is_timer_tick:
            suffix=''.join(self._typewriter_queue)
            self._typewriter_queue.clear()
        else:
            q_len=len(self._typewriter_queue)
            chunk_size=4 if q_len>50 else (2 if q_len>20 else 1)
            chars=[self._typewriter_queue.popleft() for _ in range(min(chunk_size,q_len))]
            suffix=''.join(chars)
            if self._typewriter_queue:self.stream_timer.start(16)
        if self.busy:self._replace_text(self._rendered_text+suffix)
    def switch(self):
        self.confirmation.cancel()
        if self.busy:self.stop()
        selected=next((s for s in self.store.sessions if s['id']==self.sessions.currentData()),None)
        if selected:self.session=selected;self.render()
    def new(self):self.confirmation.cancel();self.stop();self.session=self.store.new();self.reload()
    def clear(self):
        key=self.session['id'];name=self.session['title']
        self.confirmation.request(tr(f'清空会话“{name}”的全部消息？会保留会话；正在生成的回复也将停止，此操作不可撤销。'),lambda:self.clear_confirmed(key),tr('确认清空'))
    def clear_confirmed(self,key):
        if self.session['id']!=key:return
        self.stop();messages=self.session['messages'];self.session['messages']=[]
        try:self.store.save();self.status.setText(tr('当前会话消息已清空。'))
        except OSError:self.session['messages']=messages;self.status.setText(tr('清空失败，原消息已保留。'))
        self.render()
    def delete(self):
        key=self.session['id'];name=self.session['title']
        self.confirmation.request(tr(f'删除整个会话“{name}”及其消息？正在生成的回复也将停止，此操作不可撤销。'),lambda:self.delete_confirmed(key))
    def delete_confirmed(self,key):
        if self.session['id']!=key:return
        self.stop();previous=self.store.sessions;remaining=[s for s in previous if s['id']!=key]
        if not remaining:remaining=[dict(id=uuid.uuid4().hex,title=tr('新对话'),messages=[],at=time.time())]
        self.store.sessions=remaining
        try:self.store.save()
        except OSError:self.store.sessions=previous;self.status.setText(tr('删除失败，原会话已保留。'));return
        self.session=remaining[0];self.reload();self.status.setText(tr('会话已删除。'))
    def provider(self):
        self.confirmation.cancel()
        if self.embedded:
            if not self.provider_dialog:
                self.provider_dialog=ProviderDialog(self.root,self,embedded=True)
                self.provider_page=QScrollArea();self.provider_page.setWidgetResizable(True);self.provider_page.setWidget(self.provider_dialog)
                self.pages.addWidget(self.provider_page)
                self.provider_dialog.finished.connect(self.provider_finished)
            self.pages.setCurrentWidget(self.provider_page);self.provider_dialog.show();return
        if self.provider_dialog and self.provider_dialog.isVisible():self.provider_dialog.raise_();return
        self.provider_dialog=ProviderDialog(self.root,self);self.provider_dialog.finished.connect(self.provider_finished);self.provider_dialog.show()
    def provider_finished(self,result):
        if self.embedded:self.pages.setCurrentWidget(self.chat_body)
        if result==QDialog.DialogCode.Accepted:self.status.setText(tr('聊天配置已保存；尚未验证连通，发送消息时才会请求服务。'))
    def send(self):
        self.confirmation.cancel()
        if self.busy:return
        text=self.input.toPlainText().strip()
        if not text:return
        if len(text)>50000:self.status.setText(tr('单条消息请控制在50000字以内。'));return
        self.start(text,False)
    def retry(self):
        if self.busy:return
        messages=copy.deepcopy(self.session['messages'])
        if messages and messages[-1]['role']=='assistant':messages.pop()
        if messages and messages[-1]['role']=='user':self.start(messages[-1]['content'],True)
    def start(self,text,retry):
        try:config=load_chat_config(self.root)
        except OSError as error:self.status.setText(tr('聊天配置无法读取，原文件和输入已保留。')+str(error));return
        provider=next((p for p in config.get('providers',[]) if p['id']==config.get('active')),None)
        if not provider:self.status.setText(tr('请先在“模型服务”中配置接口地址、模型和密钥。'));self.provider();return
        try:provider=normalize_provider(provider);key=load_provider_key(self.root,provider)
        except ProviderValidationError as error:self.status.setText(tr(str(error))+tr(' 请在“聊天服务”中修改，输入已保留。'));return
        except OSError as error:self.status.setText(tr('无法读取聊天凭据，原文件和输入已保留。')+str(error));return
        messages=copy.deepcopy(self.session['messages'])
        if retry and messages and messages[-1]['role']=='assistant':messages.pop()
        if not retry:messages.append(dict(role='user',content=text))
        prompt=self.pet.manifest.get('systemPrompt') or config.get('system_prompt',CHAT_DEFAULT['system_prompt'])
        if prompt==CHAT_DEFAULT['system_prompt']:prompt=tr(prompt)
        payload=[dict(role='system',content=prompt)]+trim_messages(messages,config.get('history_messages',40),config.get('history_chars',24000))
        stream=ChatStream(self);self.stream=stream;self.partial='';self.busy=True
        self._typewriter_queue.clear()
        if hasattr(self.pet,'effects'):self.pet.effects.set_thinking(True)
        stream.delta.connect(lambda value:self.on_delta(stream,value));stream.done.connect(lambda value:self.on_done(stream,value))
        stream.failed.connect(lambda message:self.on_error(stream,message))
        try:stream.start(provider,key,payload)
        except (ValueError,OSError) as error:
            self.busy=False;stream.deleteLater();self.stream=None;self.status.setText(str(error));self.render()
            if hasattr(self.pet,'effects'):self.pet.effects.set_thinking(False)
            return
        self.session['messages']=messages;self.session['title']=text[:24]
        try:self.store.save()
        except OSError:
            self.stream=None;self.busy=False;stream.cancel();stream.deleteLater()
            if hasattr(self.pet,'effects'):self.pet.effects.set_thinking(False)
            self.status.setText(tr('聊天记录保存失败；输入已保留，请检查磁盘空间和目录权限。'));self.render();return
        self.input.clear()
        self.status.setText(tr('白龙正在回复…'));self.reload()
    def on_delta(self,stream,value):
        if stream is self.stream and self.busy:
            self.partial+=value;self._typewriter_queue.extend(value)
            if not self.stream_timer.isActive():self.stream_timer.start(16)
    def on_done(self,stream,value):
        if stream is not self.stream or not self.busy:return
        if self._typewriter_queue:
            suffix=''.join(self._typewriter_queue);self._typewriter_queue.clear()
            self._replace_text(self._rendered_text+suffix)
        self.stream_timer.stop()
        if hasattr(self.pet,'effects'):self.pet.effects.set_thinking(False)
        if value:self.session['messages'].append(dict(role='assistant',content=value))
        try:
            self.store.save();self.status.setText(tr('回复完成'))
        except OSError:
            self.status.setText(tr('回复已完成，但记录保存失败；请先复制回复，并检查磁盘空间和目录权限。'))
        finally:
            self.busy=False;self.stream=None;stream.deleteLater();self.render()
    def on_error(self,stream,message):
        if stream is not self.stream or not self.busy:return
        self._typewriter_queue.clear()
        if hasattr(self.pet,'effects'):self.pet.effects.set_thinking(False)
        self.busy=False;self.stream=None;stream.deleteLater();self.status.setText(message+tr('；上条消息已保留，可重试。'));self.render()
    def stop(self):
        self.stream_timer.stop();self._stream_pending.clear();self._typewriter_queue.clear()
        if hasattr(self.pet,'effects'):self.pet.effects.set_thinking(False)
        if self.stream:
            stream=self.stream;self.stream=None;self.busy=False;stream.cancel();stream.deleteLater()
            self.status.setText(tr('已停止；未完成回复没有加入历史。'))
        self.partial='';self.render()
    def closeEvent(self,event):self.stop();self.hide();event.ignore()
    def keyPressEvent(self,event):
        if self.embedded and event.key()==Qt.Key.Key_Escape:
            if self.confirmation.callback is not None:self.confirmation.cancel()
            elif self.provider_dialog and self.pages.currentWidget() is self.provider_page:self.provider_dialog.reject()
            else:self.pet.bubble.return_to_status()
            event.accept();return
        super().keyPressEvent(event)
    def shutdown(self):self.stop();self.follow_timer.stop();self.hide()
