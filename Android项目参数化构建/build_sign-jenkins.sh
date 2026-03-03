#!/bin/bash
# Malio jenkins build script
# Date 2021/12/09

##################调试参数[s]##################
##                                           ##
##     project_custom="T1Z-Haibianli"        ##
##     build_branch="IoTSDK"                 ##
##     build_is_mp="true"                    ##
##     build_remake_ota="true"               ##
##     build_commit_id="/"                   ##
##                                           ##
##################调试参数[e]##################
#project_custom="T1Z-Haibianli"              ##
#build_branch="IoTSDK"                       ##
#build_is_mp="false"                         ##
#build_remake_ota="true"                     ##
#build_commit_id="/"                         ##
###############################################
cd ${project_work_name}

BASE=`pwd`
echo "BASE=$BASE"
#占位文件
SCRIPT_RUNNING_FLAG=".byBuildScript"
#jenkins编译，不在build_sign.sh中处理交互参数
JENKINS_BUILD_REMOTE="true"

# 打印编译的项目
echo "project_custom=${project_custom}"
# 打印编译的分支
echo "build_branch=${build_branch}"
# 打印编译量产版本
echo "build_is_mp=${build_is_mp}"
# 打印编译ota测试包
echo "build_remake_ota=${build_remake_ota}"
# 打印回滚版本
echo "build_commit_id=${build_commit_id}"


#---------判断脚本是否正在运行---------------
if [ -f ${SCRIPT_RUNNING_FLAG} ];then
    if [ ${build_is_force} = "true" ];then
	    rm -v ${SCRIPT_RUNNING_FLAG}
    else
	    echo "build script is running,please wait current task to be finished"
	    cat ${SCRIPT_RUNNING_FLAG}
	    exit 0
    fi
fi
echo "begin time: $(date +%Y-%m-%d-%H:%M)" > ${SCRIPT_RUNNING_FLAG}
echo "task: $0 $@" >> ${SCRIPT_RUNNING_FLAG}
echo "host_name is $(hostname)" >> ${SCRIPT_RUNNING_FLAG}

#Android版本
android_ver="9.0"

#---------FTP登录配置---------------
function get_login_info(){
  local config_path=${BASE}/../ftp_login.conf
  HOST=`grep '^HOST=' ${config_path}`
  HOST=${HOST#*=}
  USER=`grep '^USER=' ${config_path}`
  USER=${USER#*=}
  PASSWD=`grep '^PASSWD=' ${config_path}`
  PASSWD=${PASSWD#*=}
}

#---------FTP创建文件夹---------------
function Umkdir() {
	local r
	local a
	r="$@" #$@为"1" "2" "3"（分别被包住）
	while [[ "$r" != "$a" ]] ; do
		a=${r%%/*}
		echo "mkdir $a"
		echo "cd $a"
		r=${r#*/}
	done
}

#---------异常退出---------------
function abnormal_exit()
{
	rm -v ${SCRIPT_RUNNING_FLAG}
	exit 1
}

#---------执行更新系统代码---------------
function execute_update_code()
{
	#删除残留的软件包
	rm -rvf MALIO_ROM_*
	echo "Git reset code ..."
	git reset --hard HEAD && git clean -fd
   
	echo "Up to date code ..."
	git pull --rebase 
	if (( $? != 0 ));then
		echo "Up to date code failed"
		abnormal_exit
	fi

	#根据当前分支确定是否要切换分支
	current_branch=`git symbolic-ref --short HEAD`
	if [ ${build_branch}  != ${current_branch} ];then
		git checkout ${build_branch}
		if (( $? != 0 ));then
			echo "git checkout ${build_branch} failed"
			abnormal_exit
		else
			echo "checkout ${build_branch} success"
		fi

		git pull --rebase
		if (( $? != 0 ));then
			echo "Up to date code failed"
			abnormal_exit
		fi
	fi

	#是否要回退系统版本
	if [ ${build_commit_id} != "/" ];then
		echo "git reset ${build_commit_id} ..."
		git reset --hard ${build_commit_id}
		if (( $? != 0 ));then
		   echo "git reset failed"
		   abnormal_exit
		fi
	fi

	#更新后最后三条提交记录
	git log --oneline -3
}

#---------完整编译---------------
function execute_build_all()
{
	if [ ${build_is_mp}  == "true" ];then
	    source ./build_sign.sh all ${project_custom} user MP
	else
	    source ./build_sign.sh all ${project_custom} user
	fi
}

#---------将固件上传ftp---------------
function execute_upload_code()
{
	complete_build_remakeOta=$1
	#先获取ftp登录信息
	get_login_info
	local target_product=`ls -l out/target/product/ |awk '/^d/ {print $NF}'`
	local malio_product=$(cat out/target/product/${target_product}/system/build.prop | grep ^ro.product.model | awk -F '=' '{print $2}')
	local malio_version=$(cat out/target/product/${target_product}/system/build.prop | grep ^ro.malio.build.version | awk -F '=' '{print $2}')
	images_dir=MALIO_ROM_${malio_product}_${malio_version}
	echo "images_dir=${images_dir}"
	file_name=${BASE}/${images_dir}/${images_dir}.zip
	if [ ! -f ${file_name} ];then
		echo "${file_name} does not exist..."
		abnormal_exit
	fi
	#T1Z-Haibianli拆分 T1Z Haibianli
	local array=(${project_custom//-/ })
	PDIR="data/RD/${android_ver}/${array[0]}/${array[1]}/PRO"
	ODIR="data/RD/${android_ver}/${array[0]}/${array[1]}/OTA"
	RDIR="data/OS/${android_ver}/${array[0]}/${array[1]}"

	local malio_target_files=${BASE}/${images_dir}/malio_target_files.zip
	local malio_target_files_zip=${images_dir}-${malio_target_files##*/} ##https://www.jb51.net/article/56563.htm
	local malio_full_ota_files=${BASE}/out/target/product/${target_product}/*${target_product}-ota-*.zip
	local malio_full_ota_files_zip=${images_dir}-full-update.zip
	if [ ${complete_build_remakeOta}  == "remakeOta" ];then
		#上传自增ota测试包
		ftp -in $HOST <<- EOMYF
		user $USER $PASSWD
		binary
		$(Umkdir "$ODIR")
		!echo "Upload ${malio_full_ota_files} into $ODIR ..."
		put ${malio_target_files} ${malio_target_files_zip}
		quit
		EOMYF
	else
		#登录ftp上传固件
		ftp -in $HOST <<- EOMYF
		user $USER $PASSWD
		binary
		$(Umkdir "$PDIR")
		!echo "Upload ${file_name} please wait..."
		put $file_name ${images_dir}.zip

		cd ..
		$(Umkdir "OTA")
		!echo "Upload ${malio_target_files} into $ODIR ..."
		put ${malio_target_files} ${malio_target_files_zip}

		cd /
		$(Umkdir "$RDIR")
		!echo "Upload ${malio_full_ota_files} into $RDIR ..."
		put ${malio_full_ota_files} ${malio_full_ota_files_zip}
		quit
		EOMYF
	fi
}

#---------编译ota测试包---------------
function execute_build_remakeOta()
{
	if [ ${build_remake_ota}  == "true" ];then
	    local target_name=`ls -l out/target/product/ |awk '/^d/ {print $NF}'`
	    local target_files_zip=$(ls -lt out/target/product/${target_name}/obj/PACKAGING/target_files_intermediates/*-target_files-*.zip | tail -1 | awk '{print $NF}')
	    #删除影响版本号的文件
	    rm -vf ${target_files_zip}
	    rm -vf out/target/product/${target_name}/system/build.prop
	    rm -vf out/target/product/${target_name}/obj/ETC/system_build_prop_intermediates/build.prop
	    #编译序号加1后执行remakeOta (${MAKE_TYPE} = "remakeOta")
	    source ./build_sign.sh remakeOta ${project_custom} user
	    #上传版本号自增后的malio_target_files
	    execute_upload_code "remakeOta"
	fi
}

function main()
{
    #1.编译前最佳状态，更新代码
    execute_update_code

    #2.根据传入参数完整编译
    execute_build_all

    #3.将固件上传ftp
    execute_upload_code

    #4.编译ota测试包
    execute_build_remakeOta

    #5.正常退出脚本
    echo `pwd`
    rm -v ${SCRIPT_RUNNING_FLAG}
    exit 0
}

#从main函数开始执行
main
