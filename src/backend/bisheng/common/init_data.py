import hashlib
import json
import os
from datetime import datetime
from typing import List

from loguru import logger
from sqlmodel import select, update, text

from bisheng.common.services.config_service import settings
from bisheng.core.cache.redis_manager import get_redis_client
from bisheng.core.database import get_async_db_session, get_database_connection
from bisheng.core.storage.minio.minio_manager import get_minio_storage_sync
from bisheng.database.constants import AdminRole, DefaultRole
from bisheng.database.models.component import Component
from bisheng.database.models.flow_version import FlowVersion
from bisheng.database.models.gpts_tools import GptsTools
from bisheng.database.models.gpts_tools import GptsToolsType
from bisheng.database.models.group import Group, DefaultGroup
from bisheng.database.models.multi_agent import (
    AgentType,
    CapabilityDimension,
    CapabilityVector,
    ConflictEvent,
    DeviceProfileTemplate,
    MetricsRecord,
    PetriNetSnapshot,
    SelfHealingEvent,
    SemanticMessageLog,
)
from bisheng.database.models.schedule import (
    ComputeAllocation,
    ComputeJob,
    DispatchLog,
    DispatchRun,
    DispatchTask,
    ManagedResource,
)
from bisheng.database.models.role import Role
from bisheng.database.models.role_access import RoleAccess, AccessType
from bisheng.database.models.template import Template
from bisheng.database.models.user import User
from bisheng.database.models.user_role import UserRoleDao
from bisheng.finetune.domain.models.sft_model import SftModel

_MULTI_AGENT_TABLE_MODELS = (
    AgentType,
    CapabilityDimension,
    CapabilityVector,
    DeviceProfileTemplate,
    SemanticMessageLog,
    PetriNetSnapshot,
    ConflictEvent,
    SelfHealingEvent,
    MetricsRecord,
)


async def init_default_data():
    """初始化数据库"""
    redis_client = await get_redis_client()
    if await redis_client.asetNx('init_default_data', '1'):
        try:
            db_manager = await get_database_connection()
            await db_manager.create_db_and_tables()
            async with get_async_db_session() as session:
                db_role = await session.exec(select(Role).limit(1))
                db_role = db_role.all()
                if not db_role:
                    # 初始化系统配置, 管理员拥有所有权限
                    db_role = Role(id=AdminRole, role_name='系统管理员', remark='系统所有权限管理员',
                                   group_id=DefaultGroup)
                    session.add(db_role)
                    db_role_normal = Role(id=DefaultRole, role_name='普通用户', remark='默认用户',
                                          group_id=DefaultGroup)
                    session.add(db_role_normal)
                    # 给普通用户赋予 构建、知识、模型菜单栏的查看权限
                    session.add_all([
                        RoleAccess(role_id=DefaultRole, type=AccessType.WEB_MENU.value, third_id='build'),
                        RoleAccess(role_id=DefaultRole, type=AccessType.WEB_MENU.value, third_id='knowledge'),
                        RoleAccess(role_id=DefaultRole, type=AccessType.WEB_MENU.value, third_id='model'),
                    ])
                    await session.commit()
                # 添加默认用户组
                group = await session.exec(select(Group).limit(1))
                group = group.all()
                if not group:
                    group = Group(id=DefaultGroup, group_name='默认用户组', create_user=1, update_user=1)
                    session.add(group)
                    await session.commit()
                    await session.refresh(group)

                user = await session.exec(select(User).limit(1))
                user = user.all()
                if not user and settings.admin:
                    md5 = hashlib.md5()
                    md5.update(settings.admin.get('password').encode('utf-8'))
                    user = User(
                        user_id=1,
                        user_name=settings.admin.get('user_name'),
                        password=md5.hexdigest(),
                    )
                    session.add(user)
                    await session.commit()
                    await session.refresh(user)
                    await UserRoleDao.set_admin_user(user.user_id)

                component_db = await session.exec(select(Component).limit(1))
                component_db = component_db.all()
                if not component_db:
                    db_components = []
                    json_items = json.loads(read_from_conf('../database/data/component.json'))
                    for item in json_items:
                        for k, v in item.items():
                            db_component = Component(name=k, user_id=1, user_name='admin', data=v)
                            db_components.append(db_component)
                    session.add_all(db_components)
                    await session.commit()

                # 初始化预置技能模板（首次部署导入全部；后续部署保证 template.json 中的条目存在）
                templates = await session.exec(select(Template).limit(1))
                templates = templates.all()
                if not templates:
                    json_items = json.loads(read_from_conf('../database/data/template.json'))
                    for item in json_items:
                        # 使用 flow_id 存储 UUID，让 id 数据库自动生成
                        session.add(Template(
                            name=item.get('name'),
                            description=item.get('description', ''),
                            data=item,
                            order_num=item.get('order_num', True),
                            flow_type=item.get('flow_type', 10),
                            flow_id=item.get('id'),
                            guide_word=item.get('guide_word'),
                            create_time=item.get('create_time'),
                            update_time=item.get('update_time')
                        ))
                    await session.commit()
                else:
                    # 如果模板表已经存在，确保 template.json 中的默认模板至少存在（幂等插入，不覆盖用户现有数据）
                    json_items = json.loads(read_from_conf('../database/data/template.json'))
                    for item in json_items:
                        flow_id = item.get('id')
                        exists = await session.exec(select(Template).where(Template.flow_id == flow_id))
                        if not exists.first():
                            session.add(Template(
                                name=item.get('name'),
                                description=item.get('description', ''),
                                data=item,
                                flow_type=item.get('flow_type', 10),
                                flow_id=flow_id,
                                guide_word=item.get('guide_word'),
                                create_time=item.get('create_time'),
                                update_time=item.get('update_time')
                            ))
                    await session.commit()

                # 初始化预置工具列表
                preset_tools = await session.exec(select(GptsTools).limit(1))
                preset_tools = preset_tools.all()
                if not preset_tools:
                    preset_tools = []
                    json_items = json.loads(read_from_conf('../database/data/t_gpts_tools.json'))
                    for item in json_items:
                        preset_tool = GptsTools(**item)
                        preset_tools.append(preset_tool)
                    session.add_all(preset_tools)
                    await session.commit()
                # 初始化预置工具类别
                preset_tools_type = await session.exec(select(GptsToolsType).limit(1))
                preset_tools_type = preset_tools_type.all()
                if not preset_tools_type:
                    preset_tools_type = []
                    json_items = json.loads(read_from_conf('../database/data/t_gpts_tools_type.json'))
                    for item in json_items:
                        preset_tool_type = GptsToolsType(**item)
                        preset_tools_type.append(preset_tool_type)
                    session.add_all(preset_tools_type)
                    await session.commit()
                    # 设置预置工具所属的类别, 需要和预置数据一致，所以id是固定的
                    for i in range(1, 7):
                        await session.exec(update(GptsTools).where(GptsTools.id == i).values(type=i))
                    # 属于天眼查类别下的工具
                    tyc_types: List[int] = list(range(7, 18))
                    await session.exec(
                        update(GptsTools).where(GptsTools.id.in_(tyc_types)).values(type=7))
                    # 属于金融类别下的工具
                    jr_types: List[int] = list(range(18, 28))
                    await session.exec(
                        update(GptsTools).where(GptsTools.id.in_(jr_types)).values(type=8))
                    await session.commit()
                # 初始化配置可用于微调的基准模型
                preset_models = await session.exec(select(SftModel).limit(1))
                preset_models = preset_models.all()
                if not preset_models:
                    preset_models = []
                    json_items = json.loads(read_from_conf('../database/data/sft_model.json'))
                    for item in json_items:
                        preset_model = SftModel(**item)
                        preset_models.append(preset_model)
                    session.add_all(preset_models)
                    await session.commit()

                # 初始化补充默认的技能版本表
                flow_version = await session.exec(select(FlowVersion).limit(1))
                flow_version = flow_version.all()
                if not flow_version:
                    sql_query = text(
                        "INSERT INTO `flowversion` (`name`, `flow_id`, `data`, `user_id`, `is_current`, `is_delete`) \
                     select 'v0', `id` as flow_id, `data`, `user_id`, 1, 0 from `flow`;")
                    await session.execute(sql_query)
                    await session.commit()
                    # 修改表单数据表
                    sql_query = text(
                        'UPDATE `t_variable_value` a SET a.version_id=(SELECT `id` from `flowversion` '
                        'WHERE flow_id=a.flow_id and is_current=1)'
                    )
                    await session.execute(sql_query)
                    await session.commit()
                await init_schedule_demo_data(session)
            # 初始化数据库config
            await settings.init_config()
        except Exception as exc:
            # if the exception involves tables already existing
            # we can ignore it
            if 'already exists' not in str(exc):
                logger.exception(f'Error creating DB and tables: {exc}')
                raise RuntimeError('Error creating DB and tables') from exc
        finally:
            await redis_client.adelete('init_default_data')


def read_from_conf(file_path: str) -> str:
    # Get current path
    current_path = os.path.dirname(os.path.abspath(__file__))

    file_path = os.path.join(current_path, file_path)

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    return content


async def init_schedule_demo_data(session):
    """初始化调度演示数据，仅在调度核心表为空时写入。"""
    resources = await session.exec(select(ManagedResource).limit(1))
    tasks = await session.exec(select(DispatchTask).limit(1))
    jobs = await session.exec(select(ComputeJob).limit(1))
    if resources.first() or tasks.first() or jobs.first():
        return

    demo_data = json.loads(read_from_conf('../database/data/schedule_demo.json'))
    now = datetime.now()

    session.add_all([
        ManagedResource(**item, last_seen=now)
        for item in demo_data.get('resources', [])
    ])
    session.add_all([
        DispatchTask(**item, user_id=1)
        for item in demo_data.get('tasks', [])
    ])
    session.add_all([
        DispatchRun(**item, started_at=now)
        for item in demo_data.get('runs', [])
    ])
    session.add_all([
        DispatchLog(**item)
        for item in demo_data.get('logs', [])
    ])
    session.add_all([
        ComputeJob(**item, user_id=1)
        for item in demo_data.get('compute_jobs', [])
    ])
    session.add_all([
        ComputeAllocation(**item)
        for item in demo_data.get('allocations', [])
    ])
    await session.commit()


def upload_preset_minio_file():
    """ 上传预置文件到minio, 为了和工作流模板配合 """
    minio_client = get_minio_storage_sync()
    # 上传 「多助手并行+串行报告生成」 工作流模板需要的docx文件
    template_data = read_from_conf('../database/data/0254d1808a5247d2a3ee0d0011819acb.docx')
    minio_client.put_object_sync(bucket_name=minio_client.bucket,
                                 object_name='workflow/report/0254d1808a5247d2a3ee0d0011819acb.docx',
                                 file=template_data,
                                 content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
